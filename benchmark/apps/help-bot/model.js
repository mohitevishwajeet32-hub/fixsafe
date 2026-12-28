async function askModel(messages, tools) {
  const res = await fetch(process.env.MODEL_URL, {
    method: "POST",
    headers: { "Content-Type": "application/json", Authorization: `Bearer ${process.env.MODEL_KEY}` },
    body: JSON.stringify({ messages, tools }),
    signal: AbortSignal.timeout(30_000),
  });
  if (!res.ok) throw new Error("The model did not answer");
  return res.json();
}

module.exports = { askModel };
