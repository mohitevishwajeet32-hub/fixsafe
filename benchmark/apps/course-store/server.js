const crypto = require("crypto");
const express = require("express");
const Razorpay = require("razorpay");
const { requireUser } = require("./session");
const store = require("./store");

const app = express();
const razorpay = new Razorpay({ key_id: process.env.RAZORPAY_KEY_ID, key_secret: process.env.RAZORPAY_KEY_SECRET });
app.use(express.json());

app.get("/courses", async (req, res) => {
  res.json(await store.listCourses());
});

app.post("/checkout", requireUser, async (req, res) => {
  const { courseId, amount } = req.body;
  const course = await store.findCourse(String(courseId));
  if (!course) return res.status(404).json({ error: "Course not found" });
  const order = await razorpay.orders.create({ amount, currency: "INR", receipt: `course-${course.id}` });
  await store.saveOrder({ id: order.id, userId: req.user.id, courseId: course.id, amount });
  res.json({ orderId: order.id, amount });
});

app.post("/checkout/verify", requireUser, async (req, res) => {
  const { razorpay_order_id: orderId, razorpay_payment_id: paymentId, razorpay_signature: given } = req.body;
  const order = await store.findOrder(String(orderId));
  if (!order || order.userId !== req.user.id) return res.status(404).json({ error: "Order not found" });
  const want = crypto.createHmac("sha256", process.env.RAZORPAY_KEY_SECRET).update(`${order.id}|${paymentId}`).digest();
  const got = Buffer.from(String(given), "hex");
  if (got.length !== want.length || !crypto.timingSafeEqual(got, want)) return res.status(400).json({ error: "Payment not confirmed" });
  await store.giveAccess(order.userId, order.courseId);
  res.json({ ok: true });
});

app.post("/webhooks/razorpay", async (req, res) => {
  if (req.body.event === "payment.captured") {
    const order = await store.findOrder(req.body.payload.payment.entity.order_id);
    if (order) await store.giveAccess(order.userId, order.courseId);
  }
  res.json({ ok: true });
});

app.post("/gift-cards/redeem", requireUser, async (req, res) => {
  const card = await store.findGiftCard(String(req.body.code));
  if (!card || card.used) return res.status(400).json({ error: "This card cannot be used" });
  await store.addCredit(req.user.id, card.value);
  await store.markGiftCardUsed(card.code);
  res.json({ added: card.value });
});

app.listen(process.env.PORT || 3000);
