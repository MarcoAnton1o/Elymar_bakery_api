const dbName = process.env.MONGO_DB || "bakery";
const db = db.getSiblingDB(dbName);

// --- gps_events
db.gps_events.createIndex({ loc: "2dsphere" });
db.gps_events.createIndex({ driver_id: 1, ts: -1 });
db.gps_events.createIndex({ ts: 1 }, { expireAfterSeconds: 60*60*24*90 });

// --- order_events
db.order_events.createIndex({ order_id: 1, ts: 1 });
db.order_events.createIndex({ ts: 1 }, { expireAfterSeconds: 60*60*24*180 });

// --- eta_predictions
db.eta_predictions.createIndex({ order_id: 1, created_at: -1 });
db.eta_predictions.createIndex({ "model.version": 1, created_at: -1 });
db.eta_predictions.createIndex(
  { created_at: 1 }, { expireAfterSeconds: 60*60*24*365 }
);

// --- model_registry
db.model_registry.createIndex({ name: 1, version: 1 }, { unique: true });
db.model_registry.createIndex({ status: 1, created_at: -1 });

// --- retrain_jobs
db.retrain_jobs.createIndex({ job_id: 1 }, { unique: true });
db.retrain_jobs.createIndex({ status: 1, started_at: -1 });
