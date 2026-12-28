# Payments and online stores

## Payments

- The server decides price, tax, discount, currency and quantity. Treat client totals as display only.
- Refuse negative, zero, huge and fractional quantities unless they are valid.
- Unlock an order only after a verified webhook or a server check with the gateway. A success page is not proof.
- Compare order ID, amount and currency with your own record.
- Store each event ID once, so repeats do nothing.
- Make coupons, refunds, credits and stock updates atomic.
- Check trial, referral and refund loops for repeat use.
- Handle failed renewals, refunds, cancellations, downgrades and disputes. Each must change access.
- Verify app-store purchases on the server.
- Show price, renewal and how to cancel next to the pay button. Publish a refund policy.
- Keep live keys on the live server only.
- Use the gateway's hosted card fields or page. Never store card numbers or CVV.
- Limit attempts to slow card testing.
- Compare gateway settlements with orders regularly.

## Razorpay and UPI

- Create the order on the server with a price from your own database. `amount` is in paise.
- Checkout success: compute HMAC-SHA256 of `order_id|razorpay_payment_id` with the **key secret**. Take `order_id` from your own record, not from the browser. Compare in constant time.
- Webhook: compute HMAC-SHA256 of the **raw body** with the **webhook secret**, which is a different secret, and compare it with `X-Razorpay-Signature`. Read the raw body before any JSON parser changes it.
- The same event can arrive twice or out of order. Store `x-razorpay-event-id`, and make giving access safe to repeat.
- UPI apps return a status to your phone app. It can be faked, and so can a screenshot. Unlock only after your server has confirmed the payment with the gateway or bank.
- A plain `upi://` link or a static QR code gives your server no confirmation. Use a payment provider before unlocking anything automatically.

Checked against Razorpay's documentation in December 2026.

## Checkout scripts

Any script on checkout can read what customers type. List every script, its owner and its reason. Remove the rest. Add a Content Security Policy and alerts for script changes. Stores that take cards should check the current PCI DSS duties with their payment provider.

## Shopify

- Remove unused apps and review the permissions of the others.
- Give each staff member a separate login with least access and two-step login or a passkey.
- Do not put private API tokens in theme files. Everything in a theme reaches the browser.
- Verify webhook and app proxy signatures.
- Escape customer text in Liquid and theme JavaScript.
- Turn on alerts for payout, staff and domain changes where available.

## WordPress and WooCommerce

- Keep few plugins, all maintained, with automatic updates for security fixes.
- Remove unused themes, plugins and admin accounts.
- Turn off file editing in the dashboard. Block script execution in uploads.
- Custom code: check capability **and** nonce, prepare SQL, escape output.
- Every `wp_ajax_nopriv_` action and open REST route is public. Review each one.
- Keep a tested backup outside the server.
