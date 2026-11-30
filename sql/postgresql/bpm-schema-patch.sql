-- ============================================================
-- BPM 模块 PostgreSQL 结构补丁
-- 背景：初始 PG 脚本把 JSON 形态的列建成了 varchar(255)，导致
--       简易设计器（type=20）模型发布时插入 bpm_process_definition_info
--       抛 "对于可变字符类型来说，值太长了(255)"，接口返回 500。
--       与 yudao 原版 MySQL DDL（text / varchar(4000)）对齐。
-- 适用：PostgreSQL（yudao-cloud / ft 系）
-- ============================================================

ALTER TABLE bpm.bpm_process_definition_info ALTER COLUMN simple_model TYPE text;
ALTER TABLE bpm.bpm_process_definition_info ALTER COLUMN form_conf TYPE text;
ALTER TABLE bpm.bpm_form ALTER COLUMN conf TYPE text;

-- 说明：改完列类型后，JDBC 连接里缓存的 prepared statement 可能报
-- "已缓冲的计划不能改变结果类型"，重启应用或让其重连即可。
