const { Pool } = require("pg");
const db = new Pool({ connectionString: process.env.DATABASE_URL });
const one = async (sql, values) => (await db.query(sql, values)).rows[0];

module.exports = {
  listCourses: async () => (await db.query("select id, title, price from courses limit 100")).rows,
  findCourse: id => one("select id, title, price from courses where id = $1", [id]),
  saveOrder: o => one("insert into orders (id, user_id, course_id, amount) values ($1, $2, $3, $4)", [o.id, o.userId, o.courseId, o.amount]),
  findOrder: id => one('select id, user_id as "userId", course_id as "courseId", amount from orders where id = $1', [id]),
  giveAccess: (userId, courseId) => one("insert into access (user_id, course_id) values ($1, $2) on conflict do nothing", [userId, courseId]),
  findSession: id => one("select u.id, u.email from sessions s join users u on u.id = s.user_id where s.id = $1 and s.expires_at > now()", [id]),
  findGiftCard: code => one("select code, value, used from gift_cards where code = $1", [code]),
  markGiftCardUsed: code => one("update gift_cards set used = true where code = $1", [code]),
  addCredit: (userId, value) => one("update users set credit = credit + $2 where id = $1", [userId, value]),
};
