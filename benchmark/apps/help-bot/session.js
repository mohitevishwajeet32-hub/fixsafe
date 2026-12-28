const crypto = require("crypto");

const sign = id => crypto.createHmac("sha256", process.env.SESSION_KEY).update(id).digest("hex");

function requireUser(req, res, next) {
  const [id, mark] = ((req.headers.cookie || "").match(/(?:^|; )user=([\w-]+\.[a-f0-9]{64})/)?.[1] || ".").split(".");
  const good = id && crypto.timingSafeEqual(Buffer.from(mark), Buffer.from(sign(id)));
  if (!good) return res.status(401).json({ error: "Please log in" });
  req.user = { id };
  next();
}

module.exports = { requireUser };
