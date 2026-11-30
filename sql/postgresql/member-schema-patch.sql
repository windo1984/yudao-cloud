/*
 会员模块（member schema）表结构修正脚本
 PostgreSQL

 背景：
   member 模块的 VO 把「等级图标 icon」「等级背景图 backgroundUrl」「分组备注 remark」
   定义为可选字段（只有 @URL 格式校验，没有 @NotNull），但部分环境建表时这三列被设成了
   NOT NULL，导致新增/保存时报：
     null value in column "icon" of relation "member_level" violates not-null constraint
   （前端表现为「系统异常」）。

 说明：
   ALTER COLUMN ... DROP NOT NULL 可重复执行，不会影响已有数据。
   如果你们的建表脚本已经允许为空，本脚本执行后不会有任何变化。
*/

ALTER TABLE member.member_level ALTER COLUMN icon DROP NOT NULL;
ALTER TABLE member.member_level ALTER COLUMN background_url DROP NOT NULL;
ALTER TABLE member.member_group ALTER COLUMN remark DROP NOT NULL;

/*
 补充：会员管理页与会员详情页接口 500 的字段缺失
   1) /member/user/page    → 字段 "introduction" 不存在（MemberUserDO.introduction）
   2) /member/address/list → 字段 "tenant_id" 不存在（MemberAddressDO extends TenantBaseDO）

 执行后建议断开旧连接（pg_terminate_backend）或重启后端，让连接池拿到新表结构。
*/
ALTER TABLE member.member_user
    ADD COLUMN IF NOT EXISTS introduction VARCHAR(255) DEFAULT '';

UPDATE member.member_user SET introduction = '' WHERE introduction IS NULL;

ALTER TABLE member.member_address
    ADD COLUMN IF NOT EXISTS tenant_id BIGINT NOT NULL DEFAULT 0;

