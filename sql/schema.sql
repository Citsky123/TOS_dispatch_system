-- ============================================================
-- 派遣系统 PostgreSQL Schema
-- ============================================================

-- 启用 UUID 扩展
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- ============================================================
-- 1. 人员表
-- ============================================================
CREATE TABLE personnel (
    id                  UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name                VARCHAR(64) NOT NULL,                       -- 姓名
    job_number          VARCHAR(32) UNIQUE NOT NULL,                -- 工号
    email               VARCHAR(128),                               -- Email
    status              INTEGER NOT NULL DEFAULT 1,                 -- 状态：1-上班、2-请假、3-旷工、4-离岗
    ma_number           VARCHAR(32),                                -- 必到编号
    ma_password         VARCHAR(128),                               -- 必到密码
    department_number   VARCHAR(32),                                -- 部门编号
    department_id       VARCHAR(32),                                -- 部门：HPTE/MAC/MS/设备/软体
    job_id              VARCHAR(32),                                -- 岗位：SDU/产品工程师/NPI
    leader_id           UUID REFERENCES personnel(id),              -- 直属主管
    position            VARCHAR(64),                                -- 职称
    birthday            TIMESTAMPTZ,                                -- 出生日期
    entry_date          TIMESTAMPTZ,                                -- 入职日期
    start_date          TIMESTAMPTZ,                                -- 年资起算日
    quit_date           TIMESTAMPTZ,                                -- 离职日期
    census_register     VARCHAR(256),                               -- 户籍地址
    sex                 INTEGER,                                    -- 性别：1-男，2-女
    degree              VARCHAR(32),                                -- 学位
    school              VARCHAR(128),                               -- 毕业学校
    professional        VARCHAR(128),                               -- 专业
    address             VARCHAR(256),                               -- 现居地址
    nation              VARCHAR(32),                                -- 民族
    phone               VARCHAR(20),                                -- 手机号码
    cornet              VARCHAR(32),                                -- 短号
    photo_path          VARCHAR(256),                               -- 工作照路径
    signature_path      VARCHAR(256),                               -- 签章路径
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at          TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- ============================================================
-- 2. 机种主数据表
-- ============================================================
CREATE TABLE models (
    id                  UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    model_code          VARCHAR(32) UNIQUE NOT NULL,            -- 机种编码（如 X3354）
    model_name          VARCHAR(64) NOT NULL,                   -- 机种名称（如 X3354）
    english_name        VARCHAR(64),                            -- 英文名称（如 Goodwell）
    model_type          VARCHAR(16) NOT NULL DEFAULT 'MP',     -- 机种类型：NPI / MP（量产）
    product_type        VARCHAR(32),                            -- 机种产品：IPHONE / PAD / MAC / MSFT
    primary_alert_rules JSONB,                                  -- 关联一级预警规则（JSON数组，未来对接生产数据系统，测试值超上下限触发一级预警后自动创建派遣工单，暂仅作配置占位）
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at          TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- ============================================================
-- 3. 区域表
-- ============================================================
CREATE TABLE areas (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    code            VARCHAR(32) UNIQUE NOT NULL,            -- 区域编码
    name            VARCHAR(64) NOT NULL,
    factory         VARCHAR(32),                            -- 所属厂区（一厂/二厂/三厂/四厂）
    area_type       VARCHAR(32) NOT NULL DEFAULT 'production', -- production / office / equipment / warehouse
    day_sdu_id      UUID REFERENCES personnel(id),          -- SDU白班负责人
    night_sdu_id    UUID REFERENCES personnel(id),          -- SDU夜班负责人
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- ============================================================
-- 4. 线体表
-- ============================================================
CREATE TABLE production_lines (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    line_code       VARCHAR(32) UNIQUE NOT NULL,            -- 线别编码（如 DB03, CC12）
    line_name       VARCHAR(64) NOT NULL,                   -- 线体名称
    model_id        UUID REFERENCES models(id),             -- 所属机种
    line_type       VARCHAR(16) NOT NULL DEFAULT 'MP',      -- 线体类型：NPI / MP（量产）
    line_category   VARCHAR(32),                            -- 机种类型：low_speed / high_speed / manual / auto
    area_id         UUID NOT NULL REFERENCES areas(id),     -- 所属区域
    standard_uph    INTEGER,                                -- 标准UPH
    actual_uph      INTEGER,                                -- 实际UPH（关联当日生产数据，暂由人工录入或留空）
    run_status      VARCHAR(16) NOT NULL DEFAULT 'running', -- 线体运行状态：running / stopped / dismantled
    is_npi          BOOLEAN NOT NULL DEFAULT FALSE,         -- 冗余：是否NPI线（影响派遣逻辑）
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- ============================================================
-- 5. 站别主数据表
-- ============================================================
CREATE TABLE stations (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    station_code    VARCHAR(32) UNIQUE NOT NULL,            -- 站别编码
    station_name    VARCHAR(64) NOT NULL,                   -- 站别名称：IR / FDR / WUP / FT
    terminal_ip     VARCHAR(64),                            -- 对应呼叫终端IP
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- ============================================================
-- 5.1 机种-站别关联表
-- ============================================================
CREATE TABLE model_stations (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    model_id        UUID NOT NULL REFERENCES models(id),
    station_id      UUID NOT NULL REFERENCES stations(id),
    UNIQUE(model_id, station_id)
);

-- ============================================================
-- 5.2 线体-站别关联表
-- ============================================================
CREATE TABLE line_stations (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    line_id         UUID NOT NULL REFERENCES production_lines(id),
    station_id      UUID NOT NULL REFERENCES stations(id),
    UNIQUE(line_id, station_id)
);

-- ============================================================
-- 5.3 机种-机种类型-站别通道表
-- ============================================================
CREATE TABLE line_station_channels (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    model_id        UUID NOT NULL REFERENCES models(id),
    line_category   VARCHAR(32) NOT NULL DEFAULT 'auto',  -- 机种类型：auto / low_speed / high_speed / manual
    station_id      UUID NOT NULL REFERENCES stations(id),
    channel_count   INTEGER NOT NULL DEFAULT 1,               -- 通道数量
    UNIQUE(model_id, line_category, station_id)
);

-- ============================================================
-- 6. 区域-SDU 负责人（一个区域可有多个白班/夜班SDU）
-- ============================================================
CREATE TABLE area_sdus (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    area_id         UUID NOT NULL REFERENCES areas(id) ON DELETE CASCADE,
    personnel_id    UUID NOT NULL REFERENCES personnel(id),
    shift           VARCHAR(8) NOT NULL,                     -- 'day' / 'night'
    UNIQUE(area_id, personnel_id, shift)
);

-- ============================================================
-- 7. 人员-区域关联（SDU 负责区域）
-- ============================================================
CREATE TABLE personnel_areas (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    personnel_id    UUID NOT NULL REFERENCES personnel(id),
    area_id         UUID NOT NULL REFERENCES areas(id),
    is_primary      BOOLEAN NOT NULL DEFAULT TRUE,          -- 是否主责区域
    UNIQUE(personnel_id, area_id)
);

-- ============================================================
-- 7. 人员-线体关联（机种负责人 / NPI 专属）
-- ============================================================
CREATE TABLE personnel_lines (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    personnel_id    UUID NOT NULL REFERENCES personnel(id),
    line_id         UUID NOT NULL REFERENCES production_lines(id),
    role_on_line    VARCHAR(32) NOT NULL DEFAULT 'owner',   -- owner / backup / npi_owner
    UNIQUE(personnel_id, line_id, role_on_line)
);

-- ============================================================
-- 7.1 人员-机种关联（机种负责人）
-- ============================================================
CREATE TABLE personnel_models (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    personnel_id    UUID NOT NULL REFERENCES personnel(id),
    model_id        UUID NOT NULL REFERENCES models(id),
    role            VARCHAR(32) NOT NULL DEFAULT 'owner',   -- owner / backup
    UNIQUE(personnel_id, model_id, role)
);

-- ============================================================
-- 8. 人员实时状态表
-- ============================================================
CREATE TABLE personnel_status (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    personnel_id    UUID NOT NULL REFERENCES personnel(id) UNIQUE,
    status          VARCHAR(32) NOT NULL DEFAULT 'idle',    -- idle / on_dispatch / eagle_replace / meal / not_attended / not_dispatchable
    current_work_order_id UUID,                             -- 当前工单
    last_swipe_time TIMESTAMPTZ,                            -- 最近刷卡时间
    not_dispatchable_until TIMESTAMPTZ,                     -- 不可派遣截止时间
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- ============================================================
-- 9. 工单表
-- ============================================================
CREATE TABLE work_orders (
    id                  UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    order_no            VARCHAR(64) UNIQUE NOT NULL,         -- 工单号
    order_type          VARCHAR(32) NOT NULL,                -- terminal / primary / special / oba / maintenance / support / manual_auto / manual_active
    alert_level         VARCHAR(16) NOT NULL DEFAULT 'normal', -- normal / warning / critical
    source              VARCHAR(32) NOT NULL,                -- phone_call / lab_battery / oba_abnormal / cross_dept / meeting / training / report / support_eq / support_lab / inspection / patrol / manpower / repeat_order / yield_abnormal
    line_id             UUID REFERENCES production_lines(id),
    station_id          UUID REFERENCES stations(id),
    area_id             UUID REFERENCES areas(id),
    model_id          UUID REFERENCES models(id),              -- 关联机种
    description         TEXT,
    status              VARCHAR(32) NOT NULL DEFAULT 'pending', -- pending / dispatched / arrived / processing / support_needed / closed / rejected
    priority            INTEGER NOT NULL DEFAULT 5,          -- 1-10, 10最高
    created_by          UUID REFERENCES personnel(id),       -- 创建人（老鹰）
    assigned_to         UUID REFERENCES personnel(id),       -- 被派遣人
    arrived_at          TIMESTAMPTZ,                         -- 到达时间
    arrival_timeout_min INTEGER NOT NULL DEFAULT 10,         -- 到达超时(分钟)
    processing_timeout_min INTEGER NOT NULL DEFAULT 30,      -- 处理超时(分钟)
    closed_at           TIMESTAMPTZ,
    close_reason        TEXT,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at          TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- ============================================================
-- 10. 派遣记录表
-- ============================================================
CREATE TABLE dispatch_logs (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    work_order_id   UUID NOT NULL REFERENCES work_orders(id),
    personnel_id    UUID NOT NULL REFERENCES personnel(id),
    dispatch_type   VARCHAR(32) NOT NULL,                   -- auto / manual / fallback / support
    dispatch_round  INTEGER NOT NULL DEFAULT 1,             -- 第几轮派遣
    call_count      INTEGER NOT NULL DEFAULT 0,             -- 呼叫次数
    call_failed     BOOLEAN NOT NULL DEFAULT FALSE,
    failure_reason  TEXT,
    dispatched_at   TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    responded_at    TIMESTAMPTZ,
    result          VARCHAR(32)                             -- accepted / rejected / failed / timeout
);

-- ============================================================
-- 11. 兜底派遣记录表
-- ============================================================
CREATE TABLE fallback_dispatch_logs (
    id                  UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    work_order_id       UUID NOT NULL REFERENCES work_orders(id),
    original_excluded   UUID[] NOT NULL,                    -- 原始被排除的人员ID列表
    released_personnel_id UUID NOT NULL REFERENCES personnel(id), -- 被释放的人员
    release_reason      VARCHAR(64) NOT NULL,               -- auto_work_order_timeout / meal / not_dispatchable / eagle_replace
    released_at         TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    restored_at         TIMESTAMPTZ,                        -- 恢复排除状态时间
    is_restored         BOOLEAN NOT NULL DEFAULT FALSE
);

-- ============================================================
-- 12. 拒单记录表
-- ============================================================
CREATE TABLE rejection_records (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    work_order_id   UUID NOT NULL REFERENCES work_orders(id),
    personnel_id    UUID NOT NULL REFERENCES personnel(id),
    rejected_by     UUID NOT NULL REFERENCES personnel(id), -- 拒单人（出警人员/老鹰）
    reject_type     VARCHAR(32) NOT NULL,                   -- personnel_apply / eagle_active
    reject_reason   TEXT NOT NULL,
    rejected_at     TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    escalation_required BOOLEAN NOT NULL DEFAULT FALSE      -- 是否需要升级（同线2次拒单）
);

-- ============================================================
-- 13. 支援记录表
-- ============================================================
CREATE TABLE support_records (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    work_order_id   UUID NOT NULL REFERENCES work_orders(id),
    requester_id    UUID NOT NULL REFERENCES personnel(id), -- 申请支援人
    support_personnel_id UUID REFERENCES personnel(id),     -- 支援人
    support_reason  TEXT NOT NULL,
    status          VARCHAR(32) NOT NULL DEFAULT 'pending', -- pending / assigned / completed
    requested_at    TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    completed_at    TIMESTAMPTZ
);

-- ============================================================
-- 14. 出勤刷卡记录表
-- ============================================================
CREATE TABLE attendance_swipes (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    personnel_id    UUID NOT NULL REFERENCES personnel(id),
    swipe_time      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    gate_code       VARCHAR(32),                            -- 闸机编码
    direction       VARCHAR(8) NOT NULL DEFAULT 'in'        -- in / out
);

-- ============================================================
-- 15. 呼叫记录表
-- ============================================================
CREATE TABLE call_records (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    dispatch_log_id UUID NOT NULL REFERENCES dispatch_logs(id),
    call_method     VARCHAR(16) NOT NULL,                   -- radio / phone
    call_time       TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    call_result     VARCHAR(16) NOT NULL,                   -- success / no_answer / failed
    duration_sec    INTEGER
);

-- ============================================================
-- 16. 就餐时间表
-- ============================================================
CREATE TABLE meal_times (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    personnel_id    UUID NOT NULL REFERENCES personnel(id) UNIQUE,
    shift_type      VARCHAR(16) NOT NULL DEFAULT 'day',    -- day / night
    day_lunch_start TIME,                                   -- 白班中饭开始
    day_lunch_end   TIME,                                   -- 白班中饭结束
    day_dinner_start TIME,                                  -- 白班晚饭开始
    day_dinner_end  TIME,                                   -- 白班晚饭结束
    night_lunch_start TIME,                                 -- 夜班中饭开始
    night_lunch_end  TIME,                                  -- 夜班中饭结束
    night_dinner_start TIME,                                -- 夜班晚饭开始
    night_dinner_end  TIME,                                 -- 夜班晚饭结束
    is_exempt       BOOLEAN NOT NULL DEFAULT FALSE,         -- 是否免就餐（如李亞楠：全天不可派遣时段为空）
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- ============================================================
-- 17. 系统配置表
-- ============================================================
CREATE TABLE system_config (
    config_key      VARCHAR(64) PRIMARY KEY,
    config_value    TEXT NOT NULL,
    description     TEXT,
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- ============================================================
-- 索引
-- ============================================================
CREATE INDEX idx_personnel_job_number ON personnel(job_number);
CREATE INDEX idx_personnel_status ON personnel(status);
CREATE INDEX idx_personnel_department_id ON personnel(department_id);
CREATE INDEX idx_personnel_job_id ON personnel(job_id);
CREATE INDEX idx_models_model_type ON models(model_type);
CREATE INDEX idx_models_product_type ON models(product_type);
CREATE INDEX idx_areas_factory ON areas(factory);
CREATE INDEX idx_areas_area_type ON areas(area_type);
CREATE INDEX idx_production_lines_model_id ON production_lines(model_id);
CREATE INDEX idx_production_lines_line_type ON production_lines(line_type);
CREATE INDEX idx_production_lines_run_status ON production_lines(run_status);
CREATE INDEX idx_personnel_status_status ON personnel_status(status);
CREATE INDEX idx_personnel_status_not_dispatchable ON personnel_status(not_dispatchable_until) WHERE not_dispatchable_until IS NOT NULL;
CREATE INDEX idx_work_orders_status ON work_orders(status);
CREATE INDEX idx_work_orders_line_id ON work_orders(line_id);
CREATE INDEX idx_work_orders_model_id ON work_orders(model_id);
CREATE INDEX idx_work_orders_assigned_to ON work_orders(assigned_to);
CREATE INDEX idx_work_orders_created_at ON work_orders(created_at);
CREATE INDEX idx_dispatch_logs_work_order ON dispatch_logs(work_order_id);
CREATE INDEX idx_dispatch_logs_personnel ON dispatch_logs(personnel_id);
CREATE INDEX idx_attendance_swipes_personnel_date ON attendance_swipes(personnel_id, swipe_time);
CREATE INDEX idx_personnel_areas_area ON personnel_areas(area_id);
CREATE INDEX idx_personnel_lines_line ON personnel_lines(line_id);
CREATE INDEX idx_personnel_models_model ON personnel_models(model_id);
CREATE INDEX idx_model_stations_model ON model_stations(model_id);
CREATE INDEX idx_model_stations_station ON model_stations(station_id);
CREATE INDEX idx_line_stations_line ON line_stations(line_id);
CREATE INDEX idx_line_stations_station ON line_stations(station_id);
CREATE INDEX idx_line_station_channels_model ON line_station_channels(model_id);
CREATE INDEX idx_line_station_channels_station ON line_station_channels(station_id);
CREATE INDEX idx_meal_times_personnel ON meal_times(personnel_id);

-- ============================================================
-- 默认系统配置
-- ============================================================
INSERT INTO system_config (config_key, config_value, description) VALUES
    ('arrival_timeout_npi_min', '10', 'NPI线体到达超时(分钟)'),
    ('processing_timeout_npi_min', '40', 'NPI线体处理超时(分钟)'),
    ('arrival_timeout_mp_min', '10', '量产线体到达超时(分钟)'),
    ('processing_timeout_mp_min', '30', '量产线体处理超时(分钟)'),
    ('auto_work_order_timeout_min', '40', '自主工单超时自动解除(分钟)'),
    ('not_dispatchable_duration_hours', '8', '不可派遣有效期(小时)'),
    ('call_max_attempts', '3', '最大呼叫次数'),
    ('call_interval_min', '1', '呼叫间隔(分钟)'),
    ('call_total_timeout_min', '5', '呼叫总超时(分钟)'),
    ('support_trigger_timeout_min', '30', '支援触发超时(分钟)'),
    ('rejection_escalation_count', '2', '拒单升级阈值(同线次数)'),
    ('rejection_cooldown_hours', '1', '拒单冷却时间(小时)'),
    ('meal_default_start', '11:30', '默认就餐开始时间（已弃用，使用meal_times表）'),
    ('meal_default_end', '13:00', '默认就餐结束时间（已弃用，使用meal_times表）'),
    ('shift_change_time', '19:30', '白班/夜班切换时间'),
    ('meal_rotation_alert_min', '15', '就餐轮岗提前预警时间(分钟)'),
    ('maintenance_alert_max_wait_min', '5', '保养预警最大等待(分钟)');
