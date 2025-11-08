const DB = process.env.MONGO_DB || "elymar";
const APPUSR = process.env.MONGO_APP_USER || "elymar_app";
const APPPWD = process.env.MONGO_APP_PASS || "elymar_app_123";

const dbApp = db.getSiblingDB(DB);
dbApp.createUser({
  user: APPUSR,
  pwd: APPPWD,
  roles: [{ role: "readWrite", db: DB }]
});
print(`Created app user '${APPUSR}' on DB '${DB}'`);