// A small shop API with common mistakes, on purpose. Never publish this file as an app.
const http = require("http");

const users = { ta: { id: "a", role: "user" }, tb: { id: "b", role: "user" } };
const orders = [{ id: 1, userId: "a", total: 5000, status: "pending", address: "Pune" }];

const send = (res, code, body) => {
  res.writeHead(code, { "Content-Type": "application/json", "Access-Control-Allow-Origin": "*" });
  res.end(JSON.stringify(body));
};

module.exports = http.createServer((req, res) => {
  let raw = "";
  req.on("data", d => (raw += d));
  req.on("end", () => {
    const user = users[(req.headers.authorization || "").replace("Bearer ", "")];
    const url = new URL(req.url, "http://local");
    const match = url.pathname.match(/^\/orders\/(\d+)$/);

    if (req.method === "GET" && match) {
      if (!user) return send(res, 401, {});
      return send(res, 200, orders.find(o => o.id == match[1]) || {});
    }
    if (req.method === "POST" && url.pathname === "/orders") {
      if (!user) return send(res, 401, {});
      const body = JSON.parse(raw);
      const order = { id: orders.length + 1, userId: user.id, status: "pending", ...body, total: body.price * body.qty };
      orders.push(order);
      return send(res, 201, order);
    }
    if (req.method === "POST" && url.pathname === "/webhook") {
      const body = JSON.parse(raw);
      const order = orders.find(o => o.id === body.orderId);
      order.status = "paid";
      return send(res, 200, order);
    }
    if (req.method === "GET" && url.pathname === "/admin/orders") return send(res, 200, orders);
    send(res, 404, {});
  });
});
if (require.main === module) module.exports.listen(3000, "127.0.0.1");
