db.decision_logs.find(
  { human_handoff: true },
  { _id: 0 }
).sort({ updated_at: -1 })