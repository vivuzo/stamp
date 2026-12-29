package vn.ghidau.app;

import android.annotation.SuppressLint;
import android.app.Activity;
import android.content.Context;
import android.graphics.ColorMatrix;
import android.graphics.ColorMatrixColorFilter;
import android.graphics.ImageFormat;
import android.graphics.Matrix;
import android.graphics.Paint;
import android.graphics.Rect;
import android.graphics.SurfaceTexture;
import android.hardware.camera2.CameraAccessException;
import android.hardware.camera2.CameraCaptureSession;
import android.hardware.camera2.CameraCharacteristics;
import android.hardware.camera2.CameraDevice;
import android.hardware.camera2.CameraManager;
import android.hardware.camera2.CaptureFailure;
import android.hardware.camera2.CaptureRequest;
import android.hardware.camera2.TotalCaptureResult;
import android.hardware.camera2.params.StreamConfigurationMap;
import android.media.Image;
import android.media.ImageReader;
import android.os.Build;
import android.os.Handler;
import android.os.HandlerThread;
import android.util.Range;
import android.util.Size;
import android.util.SizeF;
import android.view.Surface;
import android.view.TextureView;
import android.view.View;
import android.view.ViewGroup;
import java.io.File;
import java.io.FileOutputStream;
import java.nio.ByteBuffer;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;

/**
 * Camera gốc cho màn hình chụp ảnh. Khung ngắm nằm phía sau trang web, trang web để trống đúng chỗ đó.
 * Zoom do camera làm: từ Android 11, máy nhiều ống kính tự chuyển ống kính theo mức zoom.
 * Mọi lệnh camera chạy trên một luồng riêng (h), mọi việc với khung ngắm chạy trên luồng giao diện.
 */
final class MayAnh {

    interface KhiMo { void duoc(double mm, float nho, float lon, boolean den); void hong(String vi); }
    interface KhiChup { void duoc(File f); void hong(String vi); }

    private final Activity act;
    private final View web;
    private final ViewGroup cha;
    private final File noi;
    private final Runnable khiMat;
    private final Handler h;
    private final HandlerThread luong = new HandlerThread("may-anh");

    // Luồng giao diện
    private TextureView khung;
    private KhiMo choKhung; // lệnh mở còn đợi khung ngắm sẵn sàng
    private volatile int dung = 0; // cỡ nội dung khi đứng thẳng (rộng << 16 | cao), 0 khi chưa biết

    // Luồng camera
    private volatile int luot = 0;
    private CameraDevice may;
    private CameraCaptureSession phien;
    private ImageReader doc;
    private Surface mat;
    private CaptureRequest.Builder xem;
    private CameraCharacteristics tt;
    private Size coXem;
    private KhiMo choMo;
    private KhiChup choChup;
    private Runnable khiDong;
    private List<Runnable> doiDong = new ArrayList<>(); // lệnh đóng đang đợi tấm ảnh chụp dở
    private boolean zoomTiLe, den;
    private volatile boolean nhe; // máy yếu không nhận khung ngắm lớn thì thử lại cỡ nhỏ
    private float nho = 1, lon = 1;
    private volatile float zoom = 1;
    private int soAnh = 0;

    MayAnh(Activity act, View web, File noi, Runnable khiMat) {
        this.act = act;
        this.web = web;
        this.cha = (ViewGroup) web.getParent();
        this.noi = noi;
        this.khiMat = khiMat;
        luong.start();
        h = new Handler(luong.getLooper());
    }

    /** Tiêu cự quy đổi 35 mm ở mức 1×. Máy không công bố hoặc thông số vô lý thì trả 0. */
    static double tieuCu(CameraCharacteristics c) {
        float[] f = c.get(CameraCharacteristics.LENS_INFO_AVAILABLE_FOCAL_LENGTHS);
        SizeF s = c.get(CameraCharacteristics.SENSOR_INFO_PHYSICAL_SIZE);
        if (f == null || f.length == 0 || s == null || s.getWidth() <= 0) return 0;
        double mm = f[0] * 43.27 / Math.hypot(s.getWidth(), s.getHeight());
        return mm < 8 || mm > 300 ? 0 : mm;
    }

    /* ---------- Khung ngắm ---------- */

    /** x, y, w, h tính bằng điểm ảnh, gốc là góc trên trái của WebView. */
    void mo(boolean truoc, int x, int y, int w, int hh, int nen, float[] loc, KhiMo k) {
        final int l = ++luot;
        act.runOnUiThread(() -> {
            if (l != luot) {
                k.hong("đã đóng");
                return;
            }
            // Bản đồ xoay của khung ngắm chỉ đúng khi màn hình ở hướng gốc của máy; máy khác thì dùng cách cũ
            if (act.getWindowManager().getDefaultDisplay().getRotation() != Surface.ROTATION_0) {
                k.hong("màn hình không ở hướng gốc");
                return;
            }
            boKhung();
            dung = 0;
            TextureView t = khung = new TextureView(act);
            choKhung = k;
            t.setSurfaceTextureListener(new TextureView.SurfaceTextureListener() {
                @Override
                public void onSurfaceTextureAvailable(SurfaceTexture st, int a, int b) {
                    if (choKhung != k) return;
                    choKhung = null;
                    nhe = false;
                    h.post(() -> moMay(l, truoc, st, k, 0));
                }

                @Override
                public void onSurfaceTextureSizeChanged(SurfaceTexture st, int a, int b) { nan(); }

                @Override
                public boolean onSurfaceTextureDestroyed(SurfaceTexture st) { return true; }

                @Override
                public void onSurfaceTextureUpdated(SurfaceTexture st) {}
            });
            cha.setBackgroundColor(nen);
            web.setBackgroundColor(0);
            cha.addView(t, 0, new ViewGroup.LayoutParams(w, hh));
            dat(x, y, w, hh, loc);
        });
    }

    void doi(int x, int y, int w, int hh, float[] loc) {
        act.runOnUiThread(() -> dat(x, y, w, hh, loc));
    }

    private void dat(int x, int y, int w, int hh, float[] loc) {
        if (khung == null || w <= 0 || hh <= 0) return;
        ViewGroup.LayoutParams p = khung.getLayoutParams();
        if (p.width != w || p.height != hh) {
            p.width = w;
            p.height = hh;
            khung.setLayoutParams(p);
        }
        int[] a = new int[2], b = new int[2];
        web.getLocationInWindow(a);
        cha.getLocationInWindow(b);
        khung.setX(a[0] - b[0] + x);
        khung.setY(a[1] - b[1] + y);
        Paint s = null;
        if (loc != null && loc.length == 20) {
            s = new Paint();
            s.setColorFilter(new ColorMatrixColorFilter(new ColorMatrix(loc)));
        }
        khung.setLayerPaint(s);
        khung.post(this::nan);
    }

    /** Hệ thống kéo giãn hình cho kín khung. Bù lại để đúng tỉ lệ và lấy phần giữa, giống ảnh sẽ lưu. */
    private void nan() {
        int d = dung;
        if (khung == null || d == 0) return;
        float w = khung.getWidth(), hh = khung.getHeight(), cw = d >>> 16, ch = d & 0xffff;
        if (w <= 0 || hh <= 0) return;
        float k = Math.max(w / cw, hh / ch);
        Matrix m = new Matrix();
        m.setScale(cw * k / w, ch * k / hh, w / 2, hh / 2);
        khung.setTransform(m);
        khung.invalidate();
    }

    private void boKhung() {
        if (khung == null) return;
        cha.removeView(khung);
        khung = null;
        KhiMo k = choKhung;
        choKhung = null;
        if (k != null) k.hong("đã đóng");
    }

    /* ---------- Camera ---------- */

    @SuppressLint("MissingPermission")
    private void moMay(int l, boolean truoc, SurfaceTexture st, KhiMo k, int lan) {
        if (l != luot) {
            k.hong("đã đóng");
            return;
        }
        choMo = k;
        try {
            CameraManager m = (CameraManager) act.getSystemService(Context.CAMERA_SERVICE);
            String id = null;
            int can = truoc ? CameraCharacteristics.LENS_FACING_FRONT : CameraCharacteristics.LENS_FACING_BACK;
            for (String i : m.getCameraIdList()) {
                Integer f = m.getCameraCharacteristics(i).get(CameraCharacteristics.LENS_FACING);
                if (f != null && f == can) {
                    id = i;
                    break;
                }
            }
            if (id == null) throw new IllegalStateException("không có camera");
            tt = m.getCameraCharacteristics(id);
            StreamConfigurationMap map = tt.get(CameraCharacteristics.SCALER_STREAM_CONFIGURATION_MAP);
            Size anh = chonAnh(map.getOutputSizes(ImageFormat.JPEG));
            coXem = chonXem(map.getOutputSizes(SurfaceTexture.class), anh, nhe);
            if (coXem == null) throw new IllegalStateException("không có cỡ khung ngắm hợp");
            Integer xoay = tt.get(CameraCharacteristics.SENSOR_ORIENTATION);
            boolean ngang = xoay != null && xoay % 180 != 0;
            dung = ngang ? coXem.getHeight() << 16 | coXem.getWidth() : coXem.getWidth() << 16 | coXem.getHeight();
            act.runOnUiThread(this::nan);

            nho = lon = 1;
            zoom = 1;
            den = zoomTiLe = false;
            if (Build.VERSION.SDK_INT >= 30) {
                Range<Float> r = tt.get(CameraCharacteristics.CONTROL_ZOOM_RATIO_RANGE);
                if (r != null) {
                    zoomTiLe = true;
                    nho = r.getLower();
                    lon = r.getUpper();
                }
            }
            if (!zoomTiLe) {
                Float r = tt.get(CameraCharacteristics.SCALER_AVAILABLE_MAX_DIGITAL_ZOOM);
                if (r != null && r > 1) lon = r;
            }

            st.setDefaultBufferSize(coXem.getWidth(), coXem.getHeight());
            mat = new Surface(st);
            doc = ImageReader.newInstance(anh.getWidth(), anh.getHeight(), ImageFormat.JPEG, 2);
            doc.setOnImageAvailableListener(this::coAnh, h);
            m.openCamera(id, new CameraDevice.StateCallback() {
                @Override
                public void onOpened(CameraDevice c) {
                    may = c;
                    if (l != luot) dongMay("đã đóng");
                    else moPhien(l, () -> thuLai(l, truoc, st, k, lan));
                }

                @Override
                public void onDisconnected(CameraDevice c) { hong(c, "camera bị ứng dụng khác lấy"); }

                @Override
                public void onError(CameraDevice c, int ma) {
                    // Camera vừa đóng có khi chưa nhả hẳn: đợi một nhịp rồi thử lại
                    if ((ma == ERROR_CAMERA_IN_USE || ma == ERROR_MAX_CAMERAS_IN_USE) && may == null && lan < 4 && l == luot) {
                        c.close();
                        thuLai(l, truoc, st, k, lan);
                    } else hong(c, "camera lỗi " + ma);
                }

                private void hong(CameraDevice c, String vi) {
                    boolean dangChay = may == c && choMo == null && l == luot;
                    may = c;
                    dongMay(vi);
                    if (dangChay) khiMat.run();
                }

                @Override
                public void onClosed(CameraDevice c) { daDong(); }
            }, h);
        } catch (CameraAccessException e) {
            if (lan < 4 && l == luot && (e.getReason() == CameraAccessException.CAMERA_IN_USE || e.getReason() == CameraAccessException.MAX_CAMERAS_IN_USE)) thuLai(l, truoc, st, k, lan);
            else dongMay(e.toString());
        } catch (Exception e) {
            dongMay(e.toString());
        }
    }

    private void thuLai(int l, boolean truoc, SurfaceTexture st, KhiMo k, int lan) {
        nhaMat();
        h.postDelayed(() -> moMay(l, truoc, st, k, lan + 1), 400);
    }

    /** Ảnh: cỡ lớn nhất, ưu tiên 4:3 là trọn cảm biến. Quá 5000 điểm mỗi cạnh thì WebView dễ thiếu bộ nhớ. */
    private static Size chonAnh(Size[] ds) {
        Size t = null;
        double dt = -1;
        for (Size s : ds) {
            double d = (double) s.getWidth() * s.getHeight();
            if (Math.abs((double) s.getWidth() / s.getHeight() - 4 / 3.0) < .02) d *= 2;
            if (s.getWidth() > 5000) d = 1 / d;
            if (d > dt) {
                dt = d;
                t = s;
            }
        }
        if (t == null) throw new IllegalStateException("không có cỡ ảnh");
        return t;
    }

    private static Size chonXem(Size[] ds, Size anh, boolean nhe) {
        Size t = null;
        double r = (double) anh.getWidth() / anh.getHeight();
        for (Size s : ds)
            if (s.getWidth() <= (nhe ? 1440 : 1920) && s.getHeight() <= (nhe ? 1080 : 1440) && Math.abs((double) s.getWidth() / s.getHeight() - r) < .02 && (t == null || s.getWidth() > t.getWidth())) t = s;
        return t;
    }

    @SuppressWarnings("deprecation")
    private void moPhien(int l, Runnable lai) {
        try {
            may.createCaptureSession(Arrays.asList(mat, doc.getSurface()), new CameraCaptureSession.StateCallback() {
                @Override
                public void onConfigured(CameraCaptureSession s) {
                    if (l != luot || may == null) return;
                    phien = s;
                    try {
                        xem = may.createCaptureRequest(CameraDevice.TEMPLATE_PREVIEW);
                        xem.addTarget(mat);
                        chay();
                    } catch (Exception e) {
                        dongMay(e.toString());
                    }
                }

                @Override
                public void onConfigureFailed(CameraCaptureSession s) {
                    if (nhe || l != luot || may == null) {
                        dongMay("không mở được phiên chụp");
                        return;
                    }
                    nhe = true;
                    may.close();
                    may = null;
                    lai.run();
                }
            }, h);
        } catch (Exception e) {
            dongMay(e.toString());
        }
    }

    /** Gửi lại yêu cầu xem trước với mức zoom và đèn hiện tại. Khung hình đầu tiên ra thì coi như đã mở xong. */
    private void chay() throws CameraAccessException {
        chinh(xem);
        phien.setRepeatingRequest(xem.build(), choMo == null ? null : new CameraCaptureSession.CaptureCallback() {
            @Override
            public void onCaptureCompleted(CameraCaptureSession s, CaptureRequest r, TotalCaptureResult x) {
                KhiMo k = choMo;
                if (k == null || s != phien) return;
                choMo = null;
                k.duoc(tieuCu(tt), nho, lon, Boolean.TRUE.equals(tt.get(CameraCharacteristics.FLASH_INFO_AVAILABLE)));
            }
        }, h);
    }

    private void chinh(CaptureRequest.Builder b) {
        b.set(CaptureRequest.CONTROL_AE_MODE, CaptureRequest.CONTROL_AE_MODE_ON);
        int[] net = tt.get(CameraCharacteristics.CONTROL_AF_AVAILABLE_MODES);
        if (net != null) for (int a : net) if (a == CaptureRequest.CONTROL_AF_MODE_CONTINUOUS_PICTURE) b.set(CaptureRequest.CONTROL_AF_MODE, a);
        b.set(CaptureRequest.FLASH_MODE, den ? CaptureRequest.FLASH_MODE_TORCH : CaptureRequest.FLASH_MODE_OFF);
        float z = Math.max(nho, Math.min(lon, zoom));
        if (zoomTiLe && Build.VERSION.SDK_INT >= 30) b.set(CaptureRequest.CONTROL_ZOOM_RATIO, z);
        else {
            Rect r = tt.get(CameraCharacteristics.SENSOR_INFO_ACTIVE_ARRAY_SIZE);
            if (r == null) return;
            int w = Math.round(r.width() / z), c = Math.round(r.height() / z), x = (r.width() - w) / 2, y = (r.height() - c) / 2;
            b.set(CaptureRequest.SCALER_CROP_REGION, new Rect(x, y, x + w, y + c));
        }
    }

    private final Runnable capNhat = () -> {
        if (phien == null || xem == null) return;
        try {
            chay();
        } catch (Exception ignored) {} // phiên vừa đóng
    };

    void zoom(float z) {
        zoom = z;
        h.removeCallbacks(capNhat); // chụm nhanh thì chỉ gửi mức mới nhất
        h.post(capNhat);
    }

    void den(boolean v) {
        h.post(() -> {
            den = v;
            capNhat.run();
        });
    }

    /* ---------- Chụp ---------- */

    void chup(KhiChup k) {
        h.post(() -> {
            if (phien == null || choChup != null) {
                k.hong(phien == null ? "camera chưa mở" : "đang chụp");
                return;
            }
            choChup = k;
            try {
                CaptureRequest.Builder b = may.createCaptureRequest(CameraDevice.TEMPLATE_STILL_CAPTURE);
                b.addTarget(doc.getSurface());
                chinh(b);
                Integer xoay = tt.get(CameraCharacteristics.SENSOR_ORIENTATION);
                b.set(CaptureRequest.JPEG_ORIENTATION, xoay == null ? 0 : xoay);
                b.set(CaptureRequest.JPEG_QUALITY, (byte) 97);
                phien.capture(b.build(), new CameraCaptureSession.CaptureCallback() {
                    @Override
                    public void onCaptureFailed(CameraCaptureSession s, CaptureRequest r, CaptureFailure f) { hongChup(k, "camera không trả ảnh"); }
                }, h);
                h.postDelayed(() -> hongChup(k, "chụp quá lâu"), 8000);
            } catch (Exception e) {
                hongChup(k, e.toString());
            }
        });
    }

    private void hongChup(KhiChup k, String vi) {
        if (choChup != k) return;
        choChup = null;
        k.hong(vi);
        hetDoi();
    }

    private void coAnh(ImageReader r) {
        try (Image i = r.acquireLatestImage()) {
            KhiChup k = choChup;
            if (i == null || k == null) return;
            try {
                ByteBuffer d = i.getPlanes()[0].getBuffer();
                byte[] u = new byte[d.remaining()];
                d.get(u);
                new File(noi, "may-" + soAnh + ".jpg").delete();
                File f = new File(noi, "may-" + ++soAnh + ".jpg");
                try (FileOutputStream o = new FileOutputStream(f)) {
                    o.write(u);
                }
                choChup = null;
                k.duoc(f);
                hetDoi();
            } catch (Exception e) {
                hongChup(k, e.toString());
            }
        } catch (IllegalStateException ignored) {} // bộ đọc vừa đóng
    }

    /* ---------- Đóng ---------- */

    /** Gọi sau khi camera đã nhả hẳn, để WebView mở lại được ngay. Đang chụp dở thì đợi có ảnh rồi mới đóng, không bỏ mất tấm đó. */
    void dong(Runnable sau) {
        ++luot;
        h.post(() -> {
            if (choChup == null) {
                dongThat(sau);
                return;
            }
            doiDong.add(sau);
            List<Runnable> ds = doiDong;
            if (ds.size() == 1) h.postDelayed(() -> { if (doiDong == ds) hetDoi(); }, 6000); // chụp thiếu sáng có khi mất vài giây
        });
    }

    private void hetDoi() {
        List<Runnable> ds = doiDong;
        if (ds.isEmpty()) return;
        doiDong = new ArrayList<>();
        for (Runnable r : ds) dongThat(r);
    }

    private void dongThat(Runnable sau) {
        act.runOnUiThread(() -> {
            h.post(() -> {
                Runnable truoc = khiDong;
                Runnable moi = khiDong = truoc == null ? sau : () -> { truoc.run(); sau.run(); };
                boolean co = may != null;
                dongMay("đã đóng");
                if (co || truoc != null) h.postDelayed(() -> { if (khiDong == moi) daDong(); }, 2000);
                else daDong();
            });
            boKhung();
            web.setBackgroundColor(0xff0f2424); // như capacitor.config.json
        });
    }

    private void daDong() {
        Runnable r = khiDong;
        khiDong = null;
        if (r != null) r.run();
    }

    private void dongMay(String vi) {
        CameraDevice c = may;
        may = null;
        phien = null;
        xem = null;
        if (c != null) c.close();
        nhaMat();
        KhiMo k = choMo;
        choMo = null;
        if (k != null) k.hong(vi);
        if (choChup != null) hongChup(choChup, vi);
    }

    private void nhaMat() {
        if (doc != null) doc.close();
        if (mat != null) mat.release();
        doc = null;
        mat = null;
    }

    void tat() {
        ++luot;
        h.post(() -> dongMay("đã đóng"));
        act.runOnUiThread(this::boKhung);
        h.postDelayed(luong::quitSafely, 5000); // camera đang mở dở còn kịp đóng
    }
}
