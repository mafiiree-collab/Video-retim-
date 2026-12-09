package uz.fastbest.kartformat;

import android.app.Activity;
import android.content.Intent;
import android.content.SharedPreferences;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.os.Environment;
import android.os.Handler;
import android.os.Looper;
import android.provider.Settings;
import android.text.InputType;
import android.util.TypedValue;
import android.view.Gravity;
import android.view.View;
import android.view.ViewGroup;
import android.widget.EditText;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.Switch;
import android.widget.TextView;

import org.json.JSONObject;

import java.text.SimpleDateFormat;
import java.util.Date;
import java.util.Iterator;
import java.util.Locale;

/** Claude köprüsü ayarları, onay bekleyen silme işlemleri ve günlük. */
public class KopruActivity extends Activity {

    private static final int MP = ViewGroup.LayoutParams.MATCH_PARENT, WC = ViewGroup.LayoutParams.WRAP_CONTENT;

    private EditText token, repo, branch;
    private Switch auto;
    private TextView status, last, log, perm, battery;
    private LinearLayout waitBox;
    private String shownWait = "";
    private final Handler h = new Handler(Looper.getMainLooper());
    private final Runnable tick = new Runnable() {
        @Override
        public void run() {
            refresh();
            h.postDelayed(this, 2000);
        }
    };

    private int dp(float v) {
        return Math.round(TypedValue.applyDimension(TypedValue.COMPLEX_UNIT_DIP, v, getResources().getDisplayMetrics()));
    }

    private static GradientDrawable round(int color, int stroke, int sw, float r) {
        GradientDrawable g = new GradientDrawable();
        g.setColor(color);
        if (sw > 0) g.setStroke(sw, stroke);
        g.setCornerRadius(r);
        return g;
    }

    private TextView text(String s, float size, int color, boolean bold) {
        TextView t = new TextView(this);
        t.setText(s);
        t.setTextSize(size * Theme.SCALE);
        t.setTextColor(color);
        if (bold) t.setTypeface(Typeface.create("sans-serif-medium", Typeface.NORMAL));
        return t;
    }

    private EditText field(String hint, String value, boolean secret) {
        EditText e = new EditText(this);
        e.setHint(hint);
        e.setText(value);
        e.setSingleLine(true);
        e.setTextColor(Theme.TXT);
        e.setHintTextColor(Theme.DIM);
        e.setTextSize(15 * Theme.SCALE);
        e.setInputType(secret ? InputType.TYPE_CLASS_TEXT | InputType.TYPE_TEXT_VARIATION_PASSWORD
                : InputType.TYPE_CLASS_TEXT | InputType.TYPE_TEXT_FLAG_NO_SUGGESTIONS);
        e.setPadding(dp(12), dp(10), dp(12), dp(10));
        e.setBackground(round(Theme.FIELD, Theme.OUTLINE, dp(1), dp(10)));
        return e;
    }

    private TextView button(String s, boolean primary, View.OnClickListener l) {
        TextView b = text(s, 15, primary ? 0xFFFFFFFF : Theme.TXT, true);
        b.setGravity(Gravity.CENTER);
        b.setPadding(dp(14), dp(12), dp(14), dp(12));
        b.setBackground(primary ? round(Theme.ACCENT, 0, 0, dp(12))
                : round(Theme.alpha(Theme.ACCENT, 0x22), Theme.ACCENT, dp(1), dp(12)));
        b.setOnClickListener(l);
        return b;
    }

    private void add(LinearLayout col, View v, int top) {
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(MP, WC);
        lp.topMargin = dp(top);
        col.addView(v, lp);
    }

    @Override
    protected void onCreate(Bundle s) {
        setTheme(Theme.widgetTheme(this));
        super.onCreate(s);
        L.init(this);
        Theme.apply(this);
        build();
        if (Build.VERSION.SDK_INT >= 33
                && checkSelfPermission("android.permission.POST_NOTIFICATIONS") != android.content.pm.PackageManager.PERMISSION_GRANTED) {
            requestPermissions(new String[]{"android.permission.POST_NOTIFICATIONS"}, 7);
        }
    }

    private void build() {
        SharedPreferences p = Kopru.sp(this);
        ScrollView sv = new ScrollView(this);
        sv.setBackground(Theme.pageBg());
        sv.setFillViewport(true);
        LinearLayout col = new LinearLayout(this);
        col.setOrientation(LinearLayout.VERTICAL);
        col.setPadding(dp(18), dp(22), dp(18), dp(28));
        sv.addView(col, new ViewGroup.LayoutParams(MP, WC));

        col.addView(text("Claude Köprüsü", 24, Theme.TXT, true));
        add(col, text("Claude sadece Dahili depolama/Claude klasörüne erişebilir. Düzenlemesini istediğin dosya ve "
                + "klasörleri oraya koy. Claude GitHub'a komut yazar, uygulama komutu o klasörde uygular (listeleme, okuma, "
                + "düzenleme, ad değiştirme, zip açma…) ve sonucu geri yazar. Silme işlemleri sadece burada onaylarsan yapılır.",
                14, Theme.SUB, false), 8);

        perm = text("", 14, 0xFFFF6B6B, true);
        perm.setOnClickListener(v -> {
            try {
                startActivity(new Intent(Settings.ACTION_MANAGE_APP_ALL_FILES_ACCESS_PERMISSION,
                        Uri.parse("package:" + getPackageName())));
            } catch (Exception e) {
                startActivity(new Intent(Settings.ACTION_MANAGE_ALL_FILES_ACCESS_PERMISSION));
            }
        });
        add(col, perm, 10);

        battery = text("", 14, 0xFFFFB74D, true);
        battery.setOnClickListener(v -> {
            try {
                startActivity(new Intent(Settings.ACTION_REQUEST_IGNORE_BATTERY_OPTIMIZATIONS,
                        Uri.parse("package:" + getPackageName())));
            } catch (Exception e) {
                try {
                    startActivity(new Intent(Settings.ACTION_IGNORE_BATTERY_OPTIMIZATION_SETTINGS));
                } catch (Exception ignored) {
                }
            }
        });
        add(col, battery, 8);

        add(col, text("GitHub token", 14, Theme.TXT, true), 18);
        token = field("github_pat_… veya ghp_…", p.getString("token", ""), true);
        add(col, token, 6);
        TextView mk = text("Token nasıl alınır? Buraya dokun → GitHub'da 'Fine-grained token' oluştur, sadece bu depoyu seç, "
                + "'Contents: Read and write' izni ver.", 13, Theme.ACCENT, false);
        mk.setOnClickListener(v -> {
            try {
                startActivity(new Intent(Intent.ACTION_VIEW,
                        Uri.parse("https://github.com/settings/personal-access-tokens/new")));
            } catch (Exception ignored) {
            }
        });
        add(col, mk, 6);

        add(col, text("Depo", 14, Theme.TXT, true), 16);
        repo = field(Kopru.DEF_REPO, p.getString("repo", Kopru.DEF_REPO), false);
        add(col, repo, 6);
        add(col, text("Dal", 14, Theme.TXT, true), 12);
        branch = field(Kopru.DEF_BRANCH, p.getString("branch", Kopru.DEF_BRANCH), false);
        add(col, branch, 6);

        auto = new Switch(this);
        auto.setText("Otomatik eşitle (arka planda; iş varken 3 sn, boşta 30 sn'de bir)");
        auto.setTextColor(Theme.TXT);
        auto.setTextSize(15 * Theme.SCALE);
        auto.setChecked(p.getBoolean("auto", false));
        auto.setPadding(0, dp(8), 0, dp(8));
        add(col, auto, 14);

        LinearLayout row = new LinearLayout(this);
        row.setOrientation(LinearLayout.HORIZONTAL);
        LinearLayout.LayoutParams half = new LinearLayout.LayoutParams(0, WC, 1);
        LinearLayout.LayoutParams half2 = new LinearLayout.LayoutParams(0, WC, 1);
        half2.leftMargin = dp(10);
        row.addView(button("Kaydet ve dene", false, v -> saveAndTest()), half);
        row.addView(button("Şimdi eşitle", true, v -> {
            save();
            KopruService.start(this, true);
            status.setText("Eşitleniyor…");
        }), half2);
        add(col, row, 12);

        status = text("", 14, Theme.TXT, false);
        add(col, status, 12);
        last = text("", 13, Theme.SUB, false);
        add(col, last, 4);

        add(col, text("Onay bekleyen silme işlemleri", 17, Theme.TXT, true), 22);
        waitBox = new LinearLayout(this);
        waitBox.setOrientation(LinearLayout.VERTICAL);
        add(col, waitBox, 6);

        add(col, text("Günlük", 17, Theme.TXT, true), 22);
        log = text("", 12, Theme.SUB, false);
        log.setTypeface(Typeface.MONOSPACE);
        log.setTextIsSelectable(true);
        log.setPadding(dp(10), dp(10), dp(10), dp(10));
        log.setBackground(round(Theme.SURF, 0, 0, dp(10)));
        add(col, log, 6);

        setContentView(sv);
    }

    private void save() {
        boolean wasAuto = Kopru.sp(this).getBoolean("auto", false);
        Kopru.sp(this).edit()
                .putString("token", token.getText().toString().trim())
                .putString("repo", repo.getText().toString().trim())
                .putString("branch", branch.getText().toString().trim())
                .putBoolean("auto", auto.isChecked())
                .remove("etag")
                .apply();
        if (auto.isChecked() && !wasAuto) KopruService.start(this, false);
        if (!auto.isChecked() && wasAuto) KopruService.stop(this);
    }

    private void saveAndTest() {
        save();
        status.setText("Deneniyor…");
        new Thread(() -> {
            final String r = Kopru.test(this);
            h.post(() -> status.setText(r));
        }).start();
    }

    private void refresh() {
        boolean ok = Build.VERSION.SDK_INT < 30 || Environment.isExternalStorageManager();
        perm.setVisibility(ok ? View.GONE : View.VISIBLE);
        perm.setText("⚠ Tüm dosyalara erişim izni yok — vermek için dokun");
        boolean free = Build.VERSION.SDK_INT < 23 || ((android.os.PowerManager) getSystemService(POWER_SERVICE))
                .isIgnoringBatteryOptimizations(getPackageName());
        battery.setVisibility(free ? View.GONE : View.VISIBLE);
        battery.setText("⚡ Pil kısıtlaması açık: telefon arka planda köprüyü yavaşlatabilir ya da durdurabilir. "
                + "Kaldırmak için dokun");
        SharedPreferences p = Kopru.sp(this);
        long t = p.getLong("last", 0);
        last.setText(t == 0 ? "Henüz eşitlenmedi" : "Son kontrol: "
                + new SimpleDateFormat("dd.MM.yyyy HH:mm:ss", Locale.US).format(new Date(t)));
        log.setText(p.getString("log", "").trim().isEmpty() ? "(boş)" : p.getString("log", ""));
        JSONObject w = Kopru.waiting(this);
        String key = w.toString() + p.getString("karar", "");
        if (key.equals(shownWait)) return;
        shownWait = key;
        waitBox.removeAllViews();
        JSONObject karar;
        try {
            karar = new JSONObject(p.getString("karar", "{}"));
        } catch (Exception e) {
            karar = new JSONObject();
        }
        if (w.length() == 0) {
            waitBox.addView(text("Yok", 14, Theme.SUB, false));
            return;
        }
        for (Iterator<String> it = w.keys(); it.hasNext(); ) {
            final String id = it.next();
            LinearLayout card = new LinearLayout(this);
            card.setOrientation(LinearLayout.VERTICAL);
            card.setPadding(dp(12), dp(12), dp(12), dp(12));
            card.setBackground(round(Theme.SURF, 0xFFFF6B6B, dp(1), dp(12)));
            card.addView(text(id, 13, Theme.SUB, false));
            card.addView(text(Kopru.describe(w.optString(id)), 15, Theme.TXT, true));
            String k = karar.optString(id, "");
            if (!k.isEmpty()) {
                card.addView(text("onay".equals(k) ? "Onaylandı, uygulanıyor…" : "Reddedildi, bildiriliyor…",
                        14, Theme.ACCENT, false));
            } else {
                LinearLayout row = new LinearLayout(this);
                LinearLayout.LayoutParams a = new LinearLayout.LayoutParams(0, WC, 1);
                LinearLayout.LayoutParams b = new LinearLayout.LayoutParams(0, WC, 1);
                b.leftMargin = dp(10);
                row.addView(button("Reddet", false, v -> {
                    Kopru.decide(this, id, false);
                    KopruService.start(this, true);
                    refresh();
                }), a);
                row.addView(button("Sil (onayla)", true, v -> {
                    Kopru.decide(this, id, true);
                    KopruService.start(this, true);
                    refresh();
                }), b);
                LinearLayout.LayoutParams rp = new LinearLayout.LayoutParams(MP, WC);
                rp.topMargin = dp(10);
                card.addView(row, rp);
            }
            LinearLayout.LayoutParams cp = new LinearLayout.LayoutParams(MP, WC);
            cp.bottomMargin = dp(10);
            waitBox.addView(card, cp);
        }
    }

    @Override
    protected void onResume() {
        super.onResume();
        h.post(tick);
    }

    @Override
    protected void onPause() {
        super.onPause();
        h.removeCallbacks(tick);
    }
}
