# Overview
Flask + PostgreSQL disaster response demo: reports, explainable keyword and weighted scoring AI, team ranking (capability, Haversine distance, personnel weighted by severity), human approval, inventory, map and dashboard.

Relationships: disasters 1-N emergency_reports 1-N ai_predictions; emergency_reports N-M rescue_teams through team_assignments; users 1-N reports, assignments, audit_logs.

Limits: no user-management screen, record deletion, database migrations or PostGIS queries. The classifier is rule-based, not trained. Stock history is kept as audit log entries.
