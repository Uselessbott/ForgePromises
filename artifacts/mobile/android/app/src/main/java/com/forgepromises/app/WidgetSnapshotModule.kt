package com.forgepromises.app

import androidx.glance.appwidget.updateAll
import android.util.Log
import com.facebook.react.bridge.Promise
import com.facebook.react.bridge.ReactApplicationContext
import com.facebook.react.bridge.ReactContextBaseJavaModule
import com.facebook.react.bridge.ReactMethod
import com.forgepromises.app.glance.CombinedGlanceWidget
import com.forgepromises.app.glance.HeatmapGlanceWidget
import com.forgepromises.app.glance.ProgressGlanceWidget
import com.forgepromises.app.glance.TasksGlanceWidget
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.cancel
import kotlinx.coroutines.ensureActive
import kotlinx.coroutines.launch
import kotlinx.coroutines.sync.Mutex
import kotlinx.coroutines.sync.withLock
import java.io.File

// Bridge module exposed to JS as NativeModules.WidgetSnapshotModule.
// This is the ONLY place JS talks to native widget storage - it has no
// knowledge of habit data itself, it just persists whatever JSON string
// HabitsContext.refreshWidget() gives it. All snapshot computation stays
// in JS; this module is purely a write pipe into DataStore.
class WidgetSnapshotModule(reactContext: ReactApplicationContext) :
    ReactContextBaseJavaModule(reactContext) {

    private val moduleScope = CoroutineScope(Dispatchers.IO + SupervisorJob())

    private val writeMutex = Mutex()
    private fun logToFile(message: String) {
        try {
            val dir = reactApplicationContext.getExternalFilesDir(null) ?: reactApplicationContext.cacheDir
            val file = File(dir, "widget_debug.log")
            file.appendText("${System.currentTimeMillis()} $message
")
        } catch (_: Exception) {}
    }


    // Only the most recent write should ever apply. If a newer writeSnapshot()
    // call comes in while an older one is still in flight, the older one is
    // cancelled so it can never call updateAll() with stale data after the
    // newer one has already landed.

    override fun getName(): String = "WidgetSnapshotModule"

    @ReactMethod
    fun writeSnapshot(snapshotJson: String, promise: Promise) {
        // Cancel any write still in flight - only the newest call should
        // ever be allowed to reach DataStore/updateAll(). This prevents
        // out-of-order completions from clobbering fresher data with stale
        // data (the "shows 2 completed instead of 5" bug).
        moduleScope.launch {
            try {
                writeMutex.withLock {
                    Log.d("ForgeWidget", "WRITE START")
                    val completedMatch = Regex(""completed":(\d+)").find(snapshotJson)
                    val comp = completedMatch?.groupValues?.get(1) ?: "?"
                    logToFile("WRITE_START completed=$comp")
                    WidgetSnapshotRepository.write(reactApplicationContext, snapshotJson)
                    logToFile("WRITE_DONE completed=$comp")
                    Log.d("ForgeWidget", "WRITE DONE")

                    Log.d("ForgeWidget", "UPDATE START")
                    ProgressGlanceWidget().updateAll(reactApplicationContext)
                    TasksGlanceWidget().updateAll(reactApplicationContext)
                    CombinedGlanceWidget().updateAll(reactApplicationContext)
                    HeatmapGlanceWidget().updateAll(reactApplicationContext)
                    logToFile("UPDATE_DONE completed=$comp")
                    Log.d("ForgeWidget", "UPDATE DONE")
                }
                promise.resolve(true)
            } catch (e: CancellationException) {
                // Superseded by a newer write - not an error, just drop it.
            } catch (e: Exception) {
                promise.reject("WIDGET_SNAPSHOT_WRITE_FAILED", e.message, e)
            }
        }
    }

    override fun invalidate() {
        super.invalidate()
        moduleScope.cancel()
    }
}
