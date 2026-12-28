package com.example.tvremote

import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent
import android.hardware.ConsumerIrManager

class SendCodeReceiver : BroadcastReceiver() {
    override fun onReceive(context: Context, intent: Intent) {
        val pattern = intent.getIntArrayExtra("pattern") ?: return
        val ir = context.getSystemService(Context.CONSUMER_IR_SERVICE) as? ConsumerIrManager
        ir?.transmit(intent.getIntExtra("frequency", 38000), pattern)
    }
}
