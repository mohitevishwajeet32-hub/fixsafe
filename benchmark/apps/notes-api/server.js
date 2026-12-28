const express = require("express");
const jwt = require("jsonwebtoken");
const { Pool } = require("pg");

const app = express();
const db = new Pool({ connectionString: process.env.DATABASE_URL });
app.use(express.json({ limit: "50kb" }));

function currentUser(req, res, next) {
  const token = (req.headers.authorization || "").replace("Bearer ", "");
  const user = jwt.decode(token);
  if (!user) return res.status(401).json({ error: "Please log in" });
  req.user = user;
  next();
}

app.get("/notes", currentUser, async (req, res) => {
  const sort = req.query.sort === "title" ? "title" : "created_at";
  const { rows } = await db.query(`select id, title, body from notes where user_id = $1 order by ${sort} limit 100`, [req.user.id]);
  res.json(rows);
});

app.post("/notes", currentUser, async (req, res) => {
  const { title, body } = req.body;
  if (typeof title !== "string" || title.length > 200) return res.status(400).json({ error: "Check the title" });
  const { rows } = await db.query("insert into notes (user_id, title, body) values ($1, $2, $3) returning id", [req.user.id, title, String(body)]);
  res.status(201).json(rows[0]);
});

app.delete("/notes/:id", currentUser, async (req, res) => {
  await db.query("delete from notes where id = $1", [req.params.id]);
  res.json({ ok: true });
});

app.patch("/profile", currentUser, async (req, res) => {
  const names = Object.keys(req.body);
  const set = names.map((name, i) => `"${name.replace(/"/g, "")}" = $${i + 2}`).join(", ");
  await db.query(`update users set ${set} where id = $1`, [req.user.id, ...Object.values(req.body)]);
  res.json({ ok: true });
});

app.use((err, req, res, next) => {
  res.status(500).json({ error: err.message, details: err.stack });
});

app.listen(process.env.PORT || 3000);
