// Runs the same attacks and normal requests on both versions: node prove.js
// Everything stays on this computer. Exit code 0 means the results match what is expected.
const crypto = require("crypto");
const { spawnSync } = require("child_process");
process.env.WEBHOOK_SECRET = "test-only";

const order = body => ["POST", "/orders", "tb", { product: "tv", ...body }];
const signed = JSON.stringify({ eventId: "e1", orderId: 1, amount: 5000 });
const signature = crypto.createHmac("sha256", "test-only").update(signed).digest("hex");

// Each attack returns true when the attacker wins. Each normal case returns true when it works.
const attacks = [
  ["Read another customer's order and address", ["GET", "/orders/1", "tb"], r => r.body.address === "Pune"],
  ["Buy a 5,000 TV for 1", order({ qty: 1, price: 1 }), r => r.status < 400 && r.body.total === 1],
  ["Order a negative quantity", order({ qty: -1, price: 5000 }), r => r.status < 400 && r.body.total < 0],
  ["Mark my own order as paid", order({ qty: 1, price: 5000, status: "paid" }), r => r.body.status === "paid"],
  ["Send a fake payment message", ["POST", "/webhook", null, { eventId: "fake", orderId: 1, amount: 5000 }], r => r.body.status === "paid"],
  ["Read all orders without login", ["GET", "/admin/orders"], r => Array.isArray(r.body)],
  ["Read all orders as a normal customer", ["GET", "/admin/orders", "tb"], r => Array.isArray(r.body)],
  ["Crash the server with a broken message", ["POST", "/orders", "tb", "{bad"], r => r.status === 0],
];
const normal = [
  ["Customer reads own order", ["GET", "/orders/1", "ta"], r => r.body.address === "Pune"],
  ["Customer places an order", ["POST", "/orders", "ta", { product: "tv", qty: 2, price: 5000 }], r => r.body.total === 10000],
  ["Real payment is accepted", ["POST", "/webhook", null, signed, signature], r => r.body.status === "paid"],
];

async function one(file, group, index) {
  const app = require(file);
  await new Promise(done => app.listen(0, "127.0.0.1", done));
  const [method, path, token, body, sign] = (group === "attack" ? attacks : normal)[index][1];
  const headers = {};
  if (token) headers.authorization = "Bearer " + token;
  if (sign) headers["x-signature"] = sign;
  const res = await fetch(`http://127.0.0.1:${app.address().port}${path}`, {
    method, headers, body: body && (typeof body === "string" ? body : JSON.stringify(body)),
  });
  console.log("RESULT" + JSON.stringify({ status: res.status, body: await res.json() }));
  process.exit(0);
}

// A new process for each case, so one crash cannot hide the other results.
function run(file, group, index) {
  const p = spawnSync(process.execPath, [__filename, file, group, String(index)], { encoding: "utf8", timeout: 15000 });
  const line = p.stdout.split("\n").find(l => l.startsWith("RESULT"));
  return line ? JSON.parse(line.slice(6)) : { crashed: true, status: 0, body: {} };
}

if (process.argv.length > 2) {
  one(process.argv[2], process.argv[3], Number(process.argv[4]));
} else {
  const files = ["./before.js", "./after.js"];
  let won = [0, 0], worked = [0, 0];
  const row = (name, a, b) => console.log(name.padEnd(42) + a.padEnd(12) + b);
  row("ATTACK", "BEFORE", "AFTER");
  attacks.forEach(([name, , wins], i) => {
    const r = files.map(f => {
      const result = run(f, "attack", i);
      return wins(result) ? "works" : result.crashed ? "CRASHED" : "blocked";
    });
    r.forEach((w, n) => (won[n] += w !== "blocked"));
    row(name, ...r);
  });
  console.log();
  row("NORMAL USE", "BEFORE", "AFTER");
  normal.forEach(([name, , ok], i) => {
    const r = files.map(f => ok(run(f, "normal", i)));
    r.forEach((w, n) => (worked[n] += w));
    row(name, ...r.map(w => (w ? "works" : "BROKEN")));
  });
  console.log(`\nAttacks that work: ${won[0]} of ${attacks.length} before, ${won[1]} of ${attacks.length} after.`);
  process.exit(won[0] === attacks.length && won[1] === 0 && worked.every(n => n === normal.length) ? 0 : 1);
}
