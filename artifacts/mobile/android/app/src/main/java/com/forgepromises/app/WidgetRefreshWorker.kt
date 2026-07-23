package com.forgepromises.app

import android.content.Context
import androidx.glance.appwidget.updateAll
import androidx.work.CoroutineWorker
import androidx.work.WorkerParameters
import com.forgepromises.app.glance.CombinedGlanceWidget
import com.forgepromises.app.glance.HeatmapGlanceWidget
import com.forgepromises.app.glance.ProgressGlanceWidget
import com.forgepromises.app.glance.TasksGlanceWidget

class WidgetRefreshWorker(
    appContext: Context,
    params: WorkerParameters
) : CoroutineWorker(appContext, params) {

    override suspend fun doWork(): Result {
        ProgressGlanceWidget().updateAll(applicationContext)
        TasksGlanceWidget().updateAll(applicationContext)
        CombinedGlanceWidget().updateAll(applicationContext)
        HeatmapGlanceWidget().updateAll(applicationContext)
        return Result.success()
    }
}
