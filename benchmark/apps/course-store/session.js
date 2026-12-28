const store = require("./store");

async function requireUser(req, res, next) {
  const id = (req.headers.cookie || "").match(/(?:^|; )session=([a-f0-9]{64})(?:;|$)/)?.[1];
  const user = id && (await store.findSession(id));
  if (!user) return res.status(401).json({ error: "Please log in" });
  req.user = user;
  next();
}

module.exports = { requireUser };
