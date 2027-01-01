-- Optional: CREATE EXTENSION IF NOT EXISTS postgis;
BEGIN;
CREATE TABLE disasters (
	title VARCHAR(150) NOT NULL, 
	disaster_type VARCHAR(150) NOT NULL, 
	id SERIAL NOT NULL, 
	created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
	updated_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
	PRIMARY KEY (id)
);

CREATE INDEX ix_disasters_disaster_type ON disasters (disaster_type);

CREATE TABLE hospitals (
	name VARCHAR(150) NOT NULL, 
	location VARCHAR(150) NOT NULL, 
	total_beds INTEGER NOT NULL, 
	available_beds INTEGER NOT NULL, 
	facilities TEXT NOT NULL, 
	contact VARCHAR(150) NOT NULL, 
	id SERIAL NOT NULL, 
	created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
	updated_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
	latitude FLOAT NOT NULL, 
	longitude FLOAT NOT NULL, 
	PRIMARY KEY (id), 
	CHECK (latitude BETWEEN -90 AND 90), 
	CHECK (longitude BETWEEN -180 AND 180), 
	CHECK (available_beds>=0 AND available_beds<=total_beds), 
	UNIQUE (name)
);

CREATE TABLE rescue_teams (
	name VARCHAR(150) NOT NULL, 
	team_type VARCHAR(150) NOT NULL, 
	personnel INTEGER NOT NULL, 
	equipment TEXT NOT NULL, 
	status VARCHAR(150) NOT NULL, 
	id SERIAL NOT NULL, 
	created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
	updated_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
	latitude FLOAT NOT NULL, 
	longitude FLOAT NOT NULL, 
	PRIMARY KEY (id), 
	CHECK (latitude BETWEEN -90 AND 90), 
	CHECK (longitude BETWEEN -180 AND 180), 
	CHECK (personnel>=0), 
	CHECK (status IN ('AVAILABLE','BUSY','OFFLINE')), 
	UNIQUE (name)
);

CREATE INDEX ix_rescue_teams_status ON rescue_teams (status);

CREATE TABLE resource_stock (
	name VARCHAR(150) NOT NULL, 
	storage VARCHAR(150) NOT NULL, 
	quantity INTEGER NOT NULL, 
	minimum INTEGER NOT NULL, 
	id SERIAL NOT NULL, 
	created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
	updated_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (name, storage), 
	CHECK (quantity>=0 AND minimum>=0)
);

CREATE TABLE shelters (
	name VARCHAR(150) NOT NULL, 
	location VARCHAR(150) NOT NULL, 
	capacity INTEGER NOT NULL, 
	occupied INTEGER NOT NULL, 
	contact VARCHAR(150) NOT NULL, 
	id SERIAL NOT NULL, 
	created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
	updated_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
	latitude FLOAT NOT NULL, 
	longitude FLOAT NOT NULL, 
	PRIMARY KEY (id), 
	CHECK (latitude BETWEEN -90 AND 90), 
	CHECK (longitude BETWEEN -180 AND 180), 
	CHECK (occupied>=0 AND occupied<=capacity), 
	UNIQUE (name)
);

CREATE TABLE users (
	username VARCHAR(150) NOT NULL, 
	password_hash TEXT NOT NULL, 
	role VARCHAR(150) NOT NULL, 
	id SERIAL NOT NULL, 
	created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
	updated_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	CHECK (role IN ('admin','coordinator','operator')), 
	UNIQUE (username)
);

CREATE TABLE audit_logs (
	user_id INTEGER, 
	action TEXT NOT NULL, 
	id SERIAL NOT NULL, 
	created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
	updated_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(user_id) REFERENCES users (id)
);

CREATE TABLE emergency_reports (
	disaster_id INTEGER NOT NULL, 
	description TEXT NOT NULL, 
	location VARCHAR(150) NOT NULL, 
	affected INTEGER NOT NULL, 
	injured INTEGER NOT NULL, 
	trapped INTEGER NOT NULL, 
	water_level FLOAT NOT NULL, 
	reported_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
	reported_by INTEGER, 
	id SERIAL NOT NULL, 
	created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
	updated_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
	latitude FLOAT NOT NULL, 
	longitude FLOAT NOT NULL, 
	PRIMARY KEY (id), 
	CHECK (latitude BETWEEN -90 AND 90), 
	CHECK (longitude BETWEEN -180 AND 180), 
	CHECK (affected>=0 AND injured>=0 AND trapped>=0 AND water_level>=0), 
	FOREIGN KEY(disaster_id) REFERENCES disasters (id), 
	FOREIGN KEY(reported_by) REFERENCES users (id)
);

CREATE INDEX ix_emergency_reports_disaster_id ON emergency_reports (disaster_id);

CREATE INDEX ix_emergency_reports_reported_at ON emergency_reports (reported_at);

CREATE TABLE ai_predictions (
	report_id INTEGER NOT NULL, 
	classification VARCHAR(150) NOT NULL, 
	score INTEGER NOT NULL, 
	priority VARCHAR(150) NOT NULL, 
	explanation TEXT NOT NULL, 
	id SERIAL NOT NULL, 
	created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
	updated_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	CHECK (score BETWEEN 0 AND 100), 
	FOREIGN KEY(report_id) REFERENCES emergency_reports (id)
);

CREATE INDEX ix_ai_predictions_priority ON ai_predictions (priority);

CREATE INDEX ix_ai_predictions_report_id ON ai_predictions (report_id);

CREATE TABLE team_assignments (
	report_id INTEGER NOT NULL, 
	team_id INTEGER NOT NULL, 
	status VARCHAR(150) NOT NULL, 
	decided_by INTEGER NOT NULL, 
	id SERIAL NOT NULL, 
	created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
	updated_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	CHECK (status IN ('ASSIGNED','REJECTED','COMPLETED','CANCELLED')), 
	FOREIGN KEY(report_id) REFERENCES emergency_reports (id), 
	FOREIGN KEY(team_id) REFERENCES rescue_teams (id), 
	FOREIGN KEY(decided_by) REFERENCES users (id)
);

CREATE UNIQUE INDEX one_active_job_per_team ON team_assignments (team_id) WHERE status='ASSIGNED';
COMMIT;
