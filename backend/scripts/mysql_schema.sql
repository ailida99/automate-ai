-- AutoMate AI MySQL 8 schema
-- Generated from SQLAlchemy models. Alembic remains the source of truth.
CREATE DATABASE IF NOT EXISTS automate_ai CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE automate_ai;

-- Table: car_brand
CREATE TABLE car_brand (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	name VARCHAR(80) NOT NULL, 
	english_name VARCHAR(120), 
	country VARCHAR(60), 
	logo_url VARCHAR(500), 
	description TEXT, 
	status VARCHAR(20) NOT NULL, 
	is_demo BOOL NOT NULL, 
	created_at DATETIME NOT NULL DEFAULT (now()), 
	updated_at DATETIME NOT NULL DEFAULT (now()), 
	CONSTRAINT pk_car_brand PRIMARY KEY (id)
);

CREATE UNIQUE INDEX ix_car_brand_name ON car_brand (name);

-- Table: sys_user
CREATE TABLE sys_user (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	username VARCHAR(50) NOT NULL, 
	email VARCHAR(120) NOT NULL, 
	password_hash VARCHAR(255) NOT NULL, 
	is_active BOOL NOT NULL, 
	is_superuser BOOL NOT NULL, 
	created_at DATETIME NOT NULL DEFAULT (now()), 
	updated_at DATETIME NOT NULL DEFAULT (now()), 
	CONSTRAINT pk_sys_user PRIMARY KEY (id)
);

CREATE UNIQUE INDEX ix_sys_user_email ON sys_user (email);
CREATE UNIQUE INDEX ix_sys_user_username ON sys_user (username);

-- Table: car_series
CREATE TABLE car_series (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	brand_id INTEGER NOT NULL, 
	name VARCHAR(100) NOT NULL, 
	level VARCHAR(40), 
	description TEXT, 
	status VARCHAR(20) NOT NULL, 
	is_demo BOOL NOT NULL, 
	created_at DATETIME NOT NULL DEFAULT (now()), 
	updated_at DATETIME NOT NULL DEFAULT (now()), 
	CONSTRAINT pk_car_series PRIMARY KEY (id), 
	CONSTRAINT uq_car_series_brand_name UNIQUE (brand_id, name), 
	CONSTRAINT fk_car_series_brand_id_car_brand FOREIGN KEY(brand_id) REFERENCES car_brand (id) ON DELETE CASCADE
);

CREATE INDEX ix_car_series_brand_id ON car_series (brand_id);

-- Table: conversation
CREATE TABLE conversation (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	session_id VARCHAR(64) NOT NULL, 
	user_id INTEGER NOT NULL, 
	title VARCHAR(200) NOT NULL, 
	context_json JSON NOT NULL, 
	created_at DATETIME NOT NULL DEFAULT (now()), 
	updated_at DATETIME NOT NULL DEFAULT (now()), 
	CONSTRAINT pk_conversation PRIMARY KEY (id), 
	CONSTRAINT fk_conversation_user_id_sys_user FOREIGN KEY(user_id) REFERENCES sys_user (id) ON DELETE CASCADE
);

CREATE UNIQUE INDEX ix_conversation_session_id ON conversation (session_id);
CREATE INDEX ix_conversation_user_id ON conversation (user_id);

-- Table: knowledge_document
CREATE TABLE knowledge_document (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	uploader_id INTEGER NOT NULL, 
	title VARCHAR(200) NOT NULL, 
	source VARCHAR(300), 
	file_name VARCHAR(300) NOT NULL, 
	file_path VARCHAR(1000) NOT NULL, 
	file_type VARCHAR(20) NOT NULL, 
	file_size INTEGER NOT NULL, 
	checksum VARCHAR(64) NOT NULL, 
	status VARCHAR(30) NOT NULL, 
	chunk_count INTEGER NOT NULL, 
	vector_collection VARCHAR(120), 
	error_message TEXT, 
	extra_metadata JSON NOT NULL, 
	created_at DATETIME NOT NULL DEFAULT (now()), 
	updated_at DATETIME NOT NULL DEFAULT (now()), 
	CONSTRAINT pk_knowledge_document PRIMARY KEY (id), 
	CONSTRAINT fk_knowledge_document_uploader_id_sys_user FOREIGN KEY(uploader_id) REFERENCES sys_user (id) ON DELETE CASCADE
);

CREATE INDEX ix_knowledge_document_checksum ON knowledge_document (checksum);
CREATE INDEX ix_knowledge_document_status ON knowledge_document (status);
CREATE INDEX ix_knowledge_document_uploader_id ON knowledge_document (uploader_id);

-- Table: recommendation_record
CREATE TABLE recommendation_record (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	user_id INTEGER NOT NULL, 
	request_snapshot JSON NOT NULL, 
	weights_snapshot JSON NOT NULL, 
	algorithm_version VARCHAR(40) NOT NULL, 
	result_count INTEGER NOT NULL, 
	top_k INTEGER NOT NULL, 
	created_at DATETIME NOT NULL DEFAULT (now()), 
	updated_at DATETIME NOT NULL DEFAULT (now()), 
	CONSTRAINT pk_recommendation_record PRIMARY KEY (id), 
	CONSTRAINT fk_recommendation_record_user_id_sys_user FOREIGN KEY(user_id) REFERENCES sys_user (id) ON DELETE CASCADE
);

CREATE INDEX ix_recommendation_record_user_id ON recommendation_record (user_id);

-- Table: user_profile
CREATE TABLE user_profile (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	user_id INTEGER NOT NULL, 
	budget_min NUMERIC(12, 2), 
	budget_max NUMERIC(12, 2), 
	preferred_brand_ids JSON NOT NULL, 
	energy_types JSON NOT NULL, 
	car_types JSON NOT NULL, 
	usage_scenes JSON NOT NULL, 
	space_preference VARCHAR(20), 
	economy_preference VARCHAR(20), 
	comfort_preference VARCHAR(20), 
	power_preference VARCHAR(20), 
	extra_preferences JSON NOT NULL, 
	notes TEXT, 
	created_at DATETIME NOT NULL DEFAULT (now()), 
	updated_at DATETIME NOT NULL DEFAULT (now()), 
	CONSTRAINT pk_user_profile PRIMARY KEY (id), 
	CONSTRAINT fk_user_profile_user_id_sys_user FOREIGN KEY(user_id) REFERENCES sys_user (id) ON DELETE CASCADE
);

CREATE UNIQUE INDEX ix_user_profile_user_id ON user_profile (user_id);

-- Table: agent_execution_log
CREATE TABLE agent_execution_log (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	conversation_id INTEGER NOT NULL, 
	request_id VARCHAR(64) NOT NULL, 
	intent VARCHAR(40), 
	status VARCHAR(30) NOT NULL, 
	tool_calls JSON NOT NULL, 
	error_message TEXT, 
	latency_ms INTEGER NOT NULL, 
	created_at DATETIME NOT NULL DEFAULT (now()), 
	updated_at DATETIME NOT NULL DEFAULT (now()), 
	CONSTRAINT pk_agent_execution_log PRIMARY KEY (id), 
	CONSTRAINT fk_agent_execution_log_conversation_id_conversation FOREIGN KEY(conversation_id) REFERENCES conversation (id) ON DELETE CASCADE
);

CREATE INDEX ix_agent_execution_log_conversation_id ON agent_execution_log (conversation_id);
CREATE INDEX ix_agent_execution_log_request_id ON agent_execution_log (request_id);

-- Table: car_model
CREATE TABLE car_model (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	series_id INTEGER NOT NULL, 
	name VARCHAR(120) NOT NULL, 
	model_year INTEGER NOT NULL, 
	price_min NUMERIC(12, 2) NOT NULL, 
	price_max NUMERIC(12, 2) NOT NULL, 
	energy_type VARCHAR(40) NOT NULL, 
	car_type VARCHAR(40) NOT NULL, 
	seats INTEGER, 
	range_km INTEGER, 
	fuel_consumption NUMERIC(8, 2), 
	electric_consumption NUMERIC(8, 2), 
	power_kw NUMERIC(8, 2), 
	torque_nm INTEGER, 
	length_mm INTEGER, 
	width_mm INTEGER, 
	height_mm INTEGER, 
	wheelbase_mm INTEGER, 
	drive_type VARCHAR(40), 
	smart_driving_level VARCHAR(40), 
	description TEXT, 
	status VARCHAR(20) NOT NULL, 
	is_demo BOOL NOT NULL, 
	created_at DATETIME NOT NULL DEFAULT (now()), 
	updated_at DATETIME NOT NULL DEFAULT (now()), 
	CONSTRAINT pk_car_model PRIMARY KEY (id), 
	CONSTRAINT uq_car_model_series_name_year UNIQUE (series_id, name, model_year), 
	CONSTRAINT fk_car_model_series_id_car_series FOREIGN KEY(series_id) REFERENCES car_series (id) ON DELETE CASCADE
);

CREATE INDEX ix_car_model_car_type ON car_model (car_type);
CREATE INDEX ix_car_model_energy_type ON car_model (energy_type);
CREATE INDEX ix_car_model_filter ON car_model (series_id, energy_type, car_type, price_min);
CREATE INDEX ix_car_model_model_year ON car_model (model_year);
CREATE INDEX ix_car_model_series_id ON car_model (series_id);
CREATE INDEX ix_car_model_status ON car_model (status);

-- Table: conversation_message
CREATE TABLE conversation_message (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	conversation_id INTEGER NOT NULL, 
	`role` VARCHAR(20) NOT NULL, 
	content TEXT NOT NULL, 
	metadata_json JSON NOT NULL, 
	created_at DATETIME NOT NULL DEFAULT (now()), 
	updated_at DATETIME NOT NULL DEFAULT (now()), 
	CONSTRAINT pk_conversation_message PRIMARY KEY (id), 
	CONSTRAINT fk_conversation_message_conversation_id_conversation FOREIGN KEY(conversation_id) REFERENCES conversation (id) ON DELETE CASCADE
);

CREATE INDEX ix_conversation_message_conversation_id ON conversation_message (conversation_id);

-- Table: car_image
CREATE TABLE car_image (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	car_model_id INTEGER NOT NULL, 
	url VARCHAR(500) NOT NULL, 
	image_type VARCHAR(40) NOT NULL, 
	sort_order INTEGER NOT NULL, 
	is_primary BOOL NOT NULL, 
	created_at DATETIME NOT NULL DEFAULT (now()), 
	updated_at DATETIME NOT NULL DEFAULT (now()), 
	CONSTRAINT pk_car_image PRIMARY KEY (id), 
	CONSTRAINT fk_car_image_car_model_id_car_model FOREIGN KEY(car_model_id) REFERENCES car_model (id) ON DELETE CASCADE
);

CREATE INDEX ix_car_image_car_model_id ON car_image (car_model_id);

-- Table: car_specification
CREATE TABLE car_specification (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	car_model_id INTEGER NOT NULL, 
	battery_capacity_kwh NUMERIC(8, 2), 
	fast_charge_minutes INTEGER, 
	engine VARCHAR(120), 
	transmission VARCHAR(80), 
	front_suspension VARCHAR(120), 
	rear_suspension VARCHAR(120), 
	seat_material VARCHAR(80), 
	screen_size VARCHAR(40), 
	adas_level VARCHAR(40), 
	airbags INTEGER, 
	extra_specs JSON NOT NULL, 
	created_at DATETIME NOT NULL DEFAULT (now()), 
	updated_at DATETIME NOT NULL DEFAULT (now()), 
	CONSTRAINT pk_car_specification PRIMARY KEY (id), 
	CONSTRAINT fk_car_specification_car_model_id_car_model FOREIGN KEY(car_model_id) REFERENCES car_model (id) ON DELETE CASCADE
);

CREATE UNIQUE INDEX ix_car_specification_car_model_id ON car_specification (car_model_id);

-- Table: recommendation_detail
CREATE TABLE recommendation_detail (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	recommendation_id INTEGER NOT NULL, 
	car_model_id INTEGER NOT NULL, 
	`rank` INTEGER NOT NULL, 
	total_score NUMERIC(6, 2) NOT NULL, 
	budget_score NUMERIC(6, 2) NOT NULL, 
	energy_score NUMERIC(6, 2) NOT NULL, 
	space_score NUMERIC(6, 2) NOT NULL, 
	economy_score NUMERIC(6, 2) NOT NULL, 
	preference_score NUMERIC(6, 2) NOT NULL, 
	reasons JSON NOT NULL, 
	created_at DATETIME NOT NULL DEFAULT (now()), 
	updated_at DATETIME NOT NULL DEFAULT (now()), 
	CONSTRAINT pk_recommendation_detail PRIMARY KEY (id), 
	CONSTRAINT uq_recommendation_rank UNIQUE (recommendation_id, `rank`), 
	CONSTRAINT fk_recommendation_detail_recommendation_id_recommendation_record FOREIGN KEY(recommendation_id) REFERENCES recommendation_record (id) ON DELETE CASCADE, 
	CONSTRAINT fk_recommendation_detail_car_model_id_car_model FOREIGN KEY(car_model_id) REFERENCES car_model (id) ON DELETE CASCADE
);

CREATE INDEX ix_recommendation_detail_car_model_id ON recommendation_detail (car_model_id);
CREATE INDEX ix_recommendation_detail_recommendation_id ON recommendation_detail (recommendation_id);

-- Table: user_favorite
CREATE TABLE user_favorite (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	user_id INTEGER NOT NULL, 
	car_model_id INTEGER NOT NULL, 
	created_at DATETIME NOT NULL DEFAULT (now()), 
	updated_at DATETIME NOT NULL DEFAULT (now()), 
	CONSTRAINT pk_user_favorite PRIMARY KEY (id), 
	CONSTRAINT uq_user_favorite UNIQUE (user_id, car_model_id), 
	CONSTRAINT fk_user_favorite_user_id_sys_user FOREIGN KEY(user_id) REFERENCES sys_user (id) ON DELETE CASCADE, 
	CONSTRAINT fk_user_favorite_car_model_id_car_model FOREIGN KEY(car_model_id) REFERENCES car_model (id) ON DELETE CASCADE
);

CREATE INDEX ix_user_favorite_car_model_id ON user_favorite (car_model_id);
CREATE INDEX ix_user_favorite_user_id ON user_favorite (user_id);

