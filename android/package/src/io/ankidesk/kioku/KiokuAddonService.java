package io.ankidesk.kioku;

import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.app.Service;
import android.content.Context;
import android.content.Intent;
import android.content.pm.ServiceInfo;
import android.os.Build;
import android.os.IBinder;
import android.util.Log;

/**
 * Preferences › Advanced › Background › Keep running in the background:
 * keeps Kioku's process running, and not frozen, after it leaves the screen,
 * so add-ons that other apps connect to (AnkiConnect on 127.0.0.1:8765, for
 * Yomitan and other dictionary apps) keep answering. Without it Android
 * freezes a cached app within seconds to minutes (the cached apps freezer,
 * Android 11+) and kills it later; a frozen app accepts connections but
 * answers nothing. Like AnkiConnect Android, the service does nothing but
 * show its notification; its Stop action stops it until Kioku starts again.
 */
public class KiokuAddonService extends Service {
    private static final String TAG = "Kioku";
    private static final String CHANNEL = "background";
    private static final int NOTIFICATION = 0x6b62;
    private static final String STOP = "io.ankidesk.kioku.STOP_BACKGROUND";

    // as KiokuSyncService: a stop before onStartCommand() is only remembered
    private static boolean starting;
    private static boolean stopWhenStarted;
    private static volatile boolean running;

    /** From KiokuBridge: start (on) or stop the service. */
    static synchronized void update(Context context, boolean on) {
        Intent intent = new Intent(context, KiokuAddonService.class);
        if (on) {
            try {
                context.startForegroundService(intent);
                starting = true;
                stopWhenStarted = false;
            } catch (RuntimeException e) {
                // Android 12+ refuses while the app is in the background
                // (ForegroundServiceStartNotAllowedException); tried again on
                // the next return to the foreground
                Log.w(TAG, "cannot start the background service", e);
            }
        } else {
            running = false;
            if (starting) {
                stopWhenStarted = true;
            } else {
                context.stopService(intent);
            }
        }
    }

    /** Whether the service runs (or is about to). */
    static synchronized boolean isRunning() {
        return running || (starting && !stopWhenStarted);
    }

    private static synchronized boolean started() {
        starting = false;
        boolean stop = stopWhenStarted;
        stopWhenStarted = false;
        running = !stop;
        return stop;
    }

    @Override
    public int onStartCommand(Intent intent, int flags, int startId) {
        if (intent != null && STOP.equals(intent.getAction())) {
            synchronized (KiokuAddonService.class) {
                running = false;
            }
            stopForeground(STOP_FOREGROUND_REMOVE);
            stopSelf();
            KiokuBridge.backgroundStopRequested();
            return START_NOT_STICKY;
        }
        Notification notification = notification();
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.UPSIDE_DOWN_CAKE) {
            startForeground(NOTIFICATION, notification, ServiceInfo.FOREGROUND_SERVICE_TYPE_SPECIAL_USE);
        } else {
            startForeground(NOTIFICATION, notification);
        }
        if (started()) {
            stopForeground(STOP_FOREGROUND_REMOVE);
            stopSelf();
        }
        // add-ons live in Kioku's process: nothing to restart on its own
        return START_NOT_STICKY;
    }

    @Override
    public void onDestroy() {
        synchronized (KiokuAddonService.class) {
            running = false;
        }
        super.onDestroy();
    }

    private Notification notification() {
        NotificationManager manager = getSystemService(NotificationManager.class);
        if (manager.getNotificationChannel(CHANNEL) == null) {
            NotificationChannel channel = new NotificationChannel(CHANNEL, "Running in the background",
                    NotificationManager.IMPORTANCE_LOW);
            channel.setDescription("Shown while Kioku keeps running in the background for add-ons "
                    + "such as AnkiConnect");
            manager.createNotificationChannel(channel);
        }
        int immutable = PendingIntent.FLAG_IMMUTABLE | PendingIntent.FLAG_UPDATE_CURRENT;
        PendingIntent open = PendingIntent.getActivity(this, 0,
                new Intent(this, KiokuActivity.class)
                        .setFlags(Intent.FLAG_ACTIVITY_SINGLE_TOP | Intent.FLAG_ACTIVITY_NEW_TASK),
                immutable);
        PendingIntent stop = PendingIntent.getService(this, 2,
                new Intent(this, KiokuAddonService.class).setAction(STOP), immutable);
        return new Notification.Builder(this, CHANNEL)
                .setSmallIcon(android.R.drawable.stat_sys_upload_done)
                .setContentTitle("Kioku is running in the background")
                .setContentText("Add-ons such as AnkiConnect keep answering other apps")
                .setContentIntent(open)
                .setOngoing(true)
                .addAction(new Notification.Action.Builder(null, "Stop", stop).build())
                .build();
    }

    @Override
    public IBinder onBind(Intent intent) {
        return null;
    }
}
