// Copy this file to:
// codeReviewer/app/src/main/java/com/secure/codereviewer/data/api/StatsModels.kt
package com.secure.codereviewer.data.api

import com.google.gson.annotations.SerializedName

data class StatsSummaryResponse(
    val analyses: Int,
    val optimizations: Int,
    @SerializedName("shares_sent")
    val sharesSent: Int,
    @SerializedName("shares_received")
    val sharesReceived: Int
)
