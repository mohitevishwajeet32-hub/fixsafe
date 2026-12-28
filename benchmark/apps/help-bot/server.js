const express = require("express");
const { requireUser } = require("./session");
const { askModel } = require("./model");
const orders = require("./orders");

const app = express();
app.use(express.json({ limit: "1mb" }));
app.use(express.static("public"));

const RULES = "You help customers of an online shop. Only show an order to the customer who placed it.";
const TOOLS = {
  findOrders: ({ customerId }) => orders.list(customerId),
  cancelOrder: ({ orderId }) => orders.cancel(orderId),
};

app.post("/chat", requireUser, async (req, res) => {
  const messages = [{ role: "system", content: RULES }, ...req.body.messages];
  let reply = await askModel(messages, Object.keys(TOOLS));
  while (reply.tool) {
    const tool = TOOLS[reply.tool];
    if (!tool) break;
    messages.push({ role: "tool", content: JSON.stringify(await tool(reply.input)) });
    reply = await askModel(messages, Object.keys(TOOLS));
  }
  res.json({ text: reply.text });
});

app.listen(process.env.PORT || 3000);
