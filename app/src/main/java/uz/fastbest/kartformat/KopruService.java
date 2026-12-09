package uz.fastbest.kartformat;

import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.app.Service;
import android.content.Context;
import android.content.Intent;
import android.os.Build;
import android.os.IBinder;

import java.text.SimpleDateFormat;
import java.util.Date;
import java.util.Locale;

/** Claude köprüsünü arka planda çalıştırır: otomatik açıksa 20 saniyede bir, değilse bir kez eşitler. */
public class KopruService extends Service {

    static final String ACT_ONCE = "uz.fastbest.kartformat.KOPRU_ONCE";
    private static final String CH = "kopru";
    private static final int NID = 4061;
    private static final long PERIOD = 20000;

    private final Object waiter = new Object();
    private volatile boolean alive, kick;
    private Thread worker;

    static void start(Context c, boolean once) {
        Intent i = new Intent(c, KopruService.class);
        if (once) i.setAction(ACT_ONCE);
        try {
            if (Build.VERSION.SDK_INT >= 26) c.startForegroundService(i);
            else c.startService(i);
        } catch (RuntimeException e) {
            Kopru.log(c, "Servis başlatılamadı: " + e.getMessage());
        }
    }

    static void stop(Context c) {
        c.stopService(new Intent(c, KopruService.class));
    }

    private Notification note(String text) {
        if (Build.VERSION.SDK_INT >= 26) {
            NotificationChannel ch = new NotificationChannel(CH, "Claude köprüsü", NotificationManager.IMPORTANCE_LOW);
            ch.setShowBadge(false);
            ((NotificationManager) getSystemService(NOTIFICATION_SERVICE)).createNotificationChannel(ch);
        }
        int fl = PendingIntent.FLAG_UPDATE_CURRENT | (Build.VERSION.SDK_INT >= 23 ? PendingIntent.FLAG_IMMUTABLE : 0);
        PendingIntent open = PendingIntent.getActivity(this, 22, new Intent(this, KopruActivity.class), fl);
        Notification.Builder b = Build.VERSION.SDK_INT >= 26 ? new Notification.Builder(this, CH)
                : new Notification.Builder(this);
        return b.setSmallIcon(android.R.drawable.stat_notify_sync)
                .setContentTitle("Claude köprüsü")
                .setContentText(text)
                .setContentIntent(open)
                .setOngoing(true)
                .setOnlyAlertOnce(true)
                .setShowWhen(false)
                .build();
    }

    private void show(String text) {
        try {
            ((NotificationManager) getSystemService(NOTIFICATION_SERVICE)).notify(NID, note(text));
        } catch (RuntimeException ignored) {
        }
    }

    @Override
    public int onStartCommand(Intent intent, int flags, int startId) {
        try {
            if (Build.VERSION.SDK_INT >= 29) {
                startForeground(NID, note("Eşitleniyor…"), android.content.pm.ServiceInfo.FOREGROUND_SERVICE_TYPE_DATA_SYNC);
            } else {
                startForeground(NID, note("Eşitleniyor…"));
            }
        } catch (RuntimeException e) {
            stopSelf();
            return START_NOT_STICKY;
        }
        alive = true;
        if (worker == null || !worker.isAlive()) {
            worker = new Thread(this::loop, "kopru");
            worker.start();
        } else {
            synchronized (waiter) {
                kick = true;
                waiter.notifyAll();
            }
        }
        return auto() ? START_STICKY : START_NOT_STICKY;
    }

    private boolean auto() {
        return Kopru.sp(this).getBoolean("auto", false);
    }

    private void loop() {
        while (alive) {
            String hm = new SimpleDateFormat("HH:mm", Locale.US).format(new Date());
            try {
                int n = Kopru.sync(this);
                int w = Kopru.waiting(this).length();
                show((n > 0 ? n + " komut uygulandı • " : "") + (w > 0 ? w + " onay bekliyor • " : "")
                        + "son eşitleme " + hm);
            } catch (Exception e) {
                String m = e.getMessage() == null ? e.toString() : e.getMessage();
                Kopru.log(this, "Hata: " + m);
                show("Hata: " + m);
            }
            if (!auto()) {
                synchronized (waiter) {
                    if (!kick) break;
                    kick = false;
                }
                continue;
            }
            synchronized (waiter) {
                if (!kick) {
                    try {
                        waiter.wait(PERIOD);
                    } catch (InterruptedException ignored) {
                    }
                }
                kick = false;
            }
        }
        if (alive) stopSelf();
    }

    @Override
    public void onDestroy() {
        alive = false;
        synchronized (waiter) {
            waiter.notifyAll();
        }
        super.onDestroy();
    }

    @Override
    public IBinder onBind(Intent intent) {
        return null;
    }
}
