package com.example.tvremote

import android.content.Context

class Account(context: Context) {
    private val prefs = context.getSharedPreferences("account", Context.MODE_PRIVATE)

    fun token(): String = prefs.getString("token", "") ?: ""

    fun canSeePhoto(remoteId: Int): Boolean = prefs.getBoolean("paid_$remoteId", false)

    fun paymentFinished(remoteId: Int, resultFromPaymentApp: String) {
        if (resultFromPaymentApp.contains("Status=SUCCESS")) {
            prefs.edit().putBoolean("paid_$remoteId", true).apply()
        }
    }

    fun lastRemote(): Int = prefs.getInt("last_remote", 1)
}
