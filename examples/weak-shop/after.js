// The same API after the review. It is a teaching example, not a complete shop.
const http = require("http");
const crypto = require("crypto");
const users = { ta: { id: "a", role: "user" }, tb: { id: "b", role: "user" } };
const products = new Map([["tv", 5000]]);
const orders = [{ id: 1, userId: "a", total: 5000, status: "pending", address: "Pune" }];
const seenEvents = new Set();
const MAX_BODY = 10_000;
const secret = process.env.WEBHOOK_SECRET;
if (!secret) throw new Error("WEBHOOK_SECRET is required");

class Refused extends Error {
  constructor(code, message) {
    super(message);
    this.code = code;
  }
}
const send = (res, code, body) => {
  res.writeHead(code, { "Content-Type": "application/json", "Cache-Control": "no-store", "X-Content-Type-Options": "nosniff" });
  res.end(JSON.stringify(body));
};
const parse = raw => {
  try {
    const body = JSON.parse(raw);
    if (body && typeof body === "object") return body;
  } catch {}
  throw new Refused(400, "Invalid request");
};
const requireUser = req => {
  const token = (req.headers.authorization || "").replace("Bearer ", "");
  if (!Object.hasOwn(users, token)) throw new Refused(401, "Login required");
  return users[token];
};
const requireAdmin = req => {
  if (requireUser(req).role !== "admin") throw new Refused(403, "Not allowed");
};
const validSignature = (raw, given) => {
  const want = crypto.createHmac("sha256", secret).update(raw).digest();
  const got = Buffer.from(String(given || ""), "hex");
  return got.length === want.length && crypto.timingSafeEqual(got, want);
};

function route(req, raw) {
  const { pathname } = new URL(req.url, "http://local");
  const match = pathname.match(/^\/orders\/(\d+)$/);
  if (req.method === "GET" && match) {
    const user = requireUser(req);
    const order = orders.find(o => o.id === Number(match[1]) && o.userId === user.id);
    if (!order) throw new Refused(404, "Not found");
    return [200, order];
  }
  if (req.method === "POST" && pathname === "/orders") {
    const user = requireUser(req);
    const { product, qty } = parse(raw);
    if (!products.has(product) || !Number.isInteger(qty) || qty < 1 || qty > 20) throw new Refused(400, "Invalid order");
    const order = { id: orders.length + 1, userId: user.id, product, qty, status: "pending", total: products.get(product) * qty };
    orders.push(order);
    return [201, order];
  }
  if (req.method === "POST" && pathname === "/webhook") {
    if (!validSignature(raw, req.headers["x-signature"])) throw new Refused(401, "Invalid signature");
    const { eventId, orderId, amount } = parse(raw);
    const order = orders.find(o => o.id === orderId);
    if (!eventId || !order || order.total !== amount) throw new Refused(400, "Payment does not match");
    if (!seenEvents.has(eventId)) {
      seenEvents.add(eventId);
      order.status = "paid";
    }
    return [200, { status: order.status }];
  }
  if (req.method === "GET" && pathname === "/admin/orders") {
    requireAdmin(req);
    return [200, orders];
  }
  throw new Refused(404, "Not found");
}

module.exports = http.createServer((req, res) => {
  const chunks = [];
  let size = 0;
  req.on("data", d => {
    size += d.length;
    if (size > MAX_BODY) req.destroy();
    else chunks.push(d);
  });
  req.on("end", () => {
    try {
      send(res, ...route(req, Buffer.concat(chunks).toString("utf8")));
    } catch (e) {
      const refused = e instanceof Refused;
      if (!refused) console.error("Request failed:", e.message);
      send(res, refused ? e.code : 500, { error: refused ? e.message : "Something went wrong" });
    }
  });
});
if (require.main === module) module.exports.listen(3000, "127.0.0.1");
