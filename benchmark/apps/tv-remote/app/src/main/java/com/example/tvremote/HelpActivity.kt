package com.example.tvremote

import android.app.Activity
import android.os.Bundle
import android.webkit.JavascriptInterface
import android.webkit.WebView

class HelpActivity : Activity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        val page = intent.data?.getQueryParameter("url") ?: "https://example.com/help"
        val web = WebView(this)
        web.settings.javaScriptEnabled = true
        web.addJavascriptInterface(Bridge(), "Remote")
        web.loadUrl(page)
        setContentView(web)
    }

    inner class Bridge {
        @JavascriptInterface
        fun accountToken(): String = Account(this@HelpActivity).token()
    }
}
