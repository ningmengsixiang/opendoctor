# 10 医疗核心数据库设计规范

> 文档状态：Draft 1.0  
> 阶段：Phase 1.2 — 医疗核心数据库设计  
> 目标：形成可评审、可迁移、可测试的医疗核心逻辑与物理数据库设计基线。  
> 声明：本文件为工程设计草案，不代表已通过国家标准符合性认证、临床评审或生产安全验证。

## 1. 设计目标与架构决策

本阶段建立机构、人员、患者、预约、就诊、临床文书、诊断、检验检查、药事、随访、同意和审计的关系模型；支持机构独立部署；保护患者身份信息；保证签署记录可追溯；支持标准版本、迁移、备份和恢复。

| 编号 | 决策 | 原因 |
|---|---|---|
| ADR-DB-001 | PostgreSQL 作为首选关系数据库候选 | 事务、约束、索引和行级安全能力成熟 |
| ADR-DB-002 | V1 优先模块化单体和单一事务数据库 | 降低分布式事务复杂度 |
| ADR-DB-003 | 机构独立部署优先 | 降低跨机构数据混淆风险 |
| ADR-DB-004 | 业务记录保留机构上下文 | 支持机构级授权、审计和迁移 |
| ADR-DB-005 | 临床文书采用版本化追加模型 | 保护签署后记录完整性 |
| ADR-DB-006 | 身份敏感信息独立存储 | 缩小数据暴露面 |
| ADR-DB-007 | 审计记录独立治理 | 降低业务账号篡改审计风险 |
| ADR-DB-008 | 标准代码与内部主键分离 | 避免标准升级改变内部主键 |
| ADR-DB-009 | 不以 JSONB 替代核心关系模型 | 保证约束、查询和语义稳定 |
| ADR-DB-010 | RLS 是纵深防御而非唯一授权机制 | 数据库隔离不能替代应用授权 |

数据库版本、部署形态、加密组件和运维方案须通过 PoC 与安全评审确定。

## 2. 数据库逻辑分区

建议按业务边界划分逻辑 schema；是否物理拆库由部署规模、风险评估和机构要求决定。

| Schema | 主要内容 | 敏感等级建议 |
|---|---|---|
| iam | 用户、认证主体、角色、权限、会话 | 高 |
| org | 医疗机构、科室、机构资质 | 高 |
| practitioner | 医务人员、执业资质、机构关系 | 高 |
| patient | 患者主记录、机构患者号、关系 | 极高 |
| identity_vault | 身份证件、手机号等直接身份信息 | 极高 |
| scheduling | 预约、排班 | 高 |
| encounter | 就诊、互联网诊疗会话 | 极高 |
| clinical | 临床文书、诊断、临床记录 | 极高 |
| diagnostics | 检验检查申请、结果和报告索引 | 极高 |
| pharmacy | 药品目录、处方、审核、调剂 | 极高 |
| care | 照护计划、随访、转诊 | 高 |
| consent | 知情同意、授权、撤回 | 极高 |
| terminology | 代码体系、标准目录、值域 | 中 |
| standards | 标准注册、数据元、数据集和映射 | 中 |
| integration | 外部系统连接、消息和对账 | 高 |
| audit | 审计事件和安全证据 | 极高 |
| files | 文件元数据、对象存储引用 | 高 |
| quality | 质量事件、质控任务和整改 | 高 |
| platform | 系统配置、任务、迁移版本 | 中 |

逻辑 schema 不等于安全隔离边界。生产部署还必须配置数据库账号、网络、密钥、对象存储权限和应用层授权。

## 3. 核心 ER 关系

下图仅表示主要实体关系，不等于完整外键清单。

```mermaid
erDiagram
  ORGANIZATION ||--o{ DEPARTMENT : contains
  ORGANIZATION ||--o{ PRACTITIONER_ROLE : authorizes
  PRACTITIONER ||--o{ PRACTITIONER_CREDENTIAL : holds
  PRACTITIONER ||--o{ PRACTITIONER_ROLE : assigned
  PATIENT ||--o{ PATIENT_IDENTIFIER : has
  PATIENT ||--o{ APPOINTMENT : books
  PATIENT ||--o{ ENCOUNTER : receives
  ORGANIZATION ||--o{ ENCOUNTER : provides
  ENCOUNTER ||--o{ ENCOUNTER_PARTICIPANT : involves
  ENCOUNTER ||--o{ CLINICAL_DOCUMENT : records
  CLINICAL_DOCUMENT ||--o{ CLINICAL_DOCUMENT_VERSION : versions
  CLINICAL_DOCUMENT_VERSION ||--o{ CLINICAL_SIGNATURE : signed_by
  ENCOUNTER ||--o{ CONDITION : identifies
  ENCOUNTER ||--o{ SERVICE_REQUEST : orders
  SERVICE_REQUEST ||--o{ OBSERVATION : produces
  SERVICE_REQUEST ||--o{ DIAGNOSTIC_REPORT : reported
  ENCOUNTER ||--o{ MEDICATION_REQUEST : prescribes
  MEDICATION_REQUEST ||--o{ MEDICATION_REQUEST_LINE : contains
  PATIENT ||--o{ CONSENT : grants
  PATIENT ||--o{ FOLLOW_UP_TASK : follows
```

## 4. 全局数据建模约定

### 4.1 主键与外部标识

- 内部主键统一采用 UUID，建议 UUIDv7；环境不支持时可采用 UUIDv4。
- 内部主键不得使用身份证号、手机号、医保号、病历号或标准代码。
- 外部系统标识必须包含来源系统、机构上下文、外部资源类型和外部标识。
- 外部标识唯一性按来源系统及机构范围建立，不默认全局唯一。
- 标准代码必须同时记录 code system 和版本。

### 4.2 通用字段

适用的业务表可采用：id、organization_id、created_at、created_by、updated_at、updated_by、version、source_system_id、external_id。纯标准目录表、不可变事件表和关联表按自身语义设计，不机械增加全部字段。

### 4.3 机构上下文

- 机构上下文由服务端从已认证主体和有效机构成员关系中确定。
- 客户端提交 organization_id 不构成授权证据。
- 跨机构访问必须有明确业务关系、目的、授权和审计。
- 独立部署时仍保留机构 ID，便于迁移和标准化导出。

### 4.4 历史记录

- 临床记录、处方、审计事件、签署证据和医疗报告不得使用普通软删除掩盖历史。
- 可撤销业务对象使用明确状态、撤销原因、操作者、时间和替代关系。
- 不得以级联删除方式删除患者关联的临床记录。

## 5. 核心表设计

以下为逻辑结构和 PostgreSQL 候选类型建议。国家标准字段类型、长度、格式和必选性必须在正式数据元映射完成后逐项核验。

### 5.1 机构与科室

org.organization：
- id UUID，主键；
- organization_code，机构编码及编码体系；
- name，机构名称；
- organization_type，机构类型代码引用；
- license_status，许可状态；
- valid_from、valid_to，有效区间；
- parent_organization_id，可空自关联；
- status，生命周期状态。

org.department：
- id UUID，主键；
- organization_id，机构外键；
- department_code，科室编码；
- name，科室名称；
- parent_department_id，可空自关联；
- status，状态。

建议唯一约束为 organization_id + department_code。

### 5.2 医务人员与执业资质

核心表：
- practitioner.practitioner：人员主体最小必要信息；
- practitioner.practitioner_credential：资格类型、证书受控引用、核验机构、核验时间、有效期、状态和证据引用；
- practitioner.practitioner_role：人员与机构、科室、角色、执业类别、执业范围、授权状态和生效区间。

关键约束：
- 人员身份、医师资格、执业注册、机构关系和平台角色必须分离；
- 角色授权不等于执业资质；
- 资质有效性必须在关键医疗操作时重新判定；
- 资质撤销和过期应保留历史事件。

### 5.3 患者主索引与身份保险库

patient.patient：
- id UUID，内部患者主键；
- organization_id，机构数据边界；
- patient_status，状态；
- gender_concept_id，代码体系引用；
- birth_date，按最小必要原则保存；
- deceased_at，可空且受限访问；
- created_at，创建时间。

patient.patient_identifier 保存标识类型、发行机构、受保护索引、有效期和核验状态。身份证件号原文不放入普通业务表。

identity_vault.identity_record 保存加密后的身份原文、密钥版本、字段类型、受控检索 HMAC/盲索引、数据来源和核验状态。加密方案、HSM/KMS、盲索引算法和密钥轮换须经安全评审；禁止将密钥硬编码在应用代码或仓库中。

患者重复识别采用可解释匹配规则和人工核验，不得仅凭姓名相同自动合并。

### 5.4 预约与就诊

scheduling.appointment 保存患者、机构、科室、医务人员、预约时段、渠道、状态和取消原因。

encounter.encounter 保存：
- id、organization_id、patient_id；
- appointment_id，可空；
- encounter_type，诊疗类型代码引用；
- status，业务状态；
- started_at、ended_at；
- responsible_practitioner_id；
- disposition_code，就诊结局代码引用；
- version，并发控制版本。

预约和就诊必须分离；取消预约不等于删除就诊，在线会话创建也不代表诊疗完成。

### 5.5 临床文书和签署

clinical.clinical_document 保存文书身份、机构、患者、就诊、文书类型、当前状态、当前版本号和创建人。

clinical.clinical_document_version 保存：
- id、document_id、version_no；
- content_format；
- content_json，受定义的结构化内容快照；
- content_hash；
- authored_at、author_id；
- amendment_reason；
- based_on_version_id；
- status：draft / pending_signature / signed / superseded。

唯一约束为 document_id + version_no。

clinical.clinical_signature 保存签署人、签署身份上下文、签署时间、签署方式、签署证据、签名服务返回标识、所签内容哈希和验证结果。

签署后版本必须不可变。更正创建新版本并关联旧版本；不得更新原签署内容或复用原签署证据。数据库权限和触发器应拒绝普通业务账号修改已签署版本。

### 5.6 诊断与临床发现

clinical.condition 保存患者、就诊、诊断代码断言、诊断类别、临床状态、验证状态、起止时间、记录医师和来源。

诊断代码采用独立编码断言结构，不能把多个编码体系混在一个字段中。诊断名称文本不能替代诊断代码体系和版本。

### 5.7 检验检查

diagnostics.service_request 保存申请机构、患者、就诊、申请医师、项目、优先级、申请时间、状态和来源系统。

diagnostics.observation 保存结果主体、结果代码断言、数值/文本/代码结果、单位、参考范围、异常标记、采集时间、检测时间、执行机构和来源报告引用。

diagnostics.diagnostic_report 保存报告标识、状态、报告时间、审核人、报告文件引用、报告版本和来源系统。

检验项目目录须评估 WS/T 886—2026 的适用性；正式文本未核验前不预置猜测代码。

### 5.8 药品与处方

pharmacy.medication_catalog_item 保存药品目录标识、代码体系、通用名称、剂型、规格、生产企业、批准信息、有效期和来源版本。

pharmacy.medication_request 保存患者、就诊、处方医师、机构、签署状态、签署时间、审核状态、来源和撤销原因。

pharmacy.medication_request_line 保存药品目录项、剂量、剂量单位、给药途径、频次、疗程、数量、用法说明及代码体系引用。

关键约束：
- 处方由有权接诊医师本人完成并签署；
- AI 不得自动生成并提交处方；
- 签署时重新校验医师执业资格、范围和授权；
- 已签署处方的更正、撤销必须形成新事件和审计证据；
- 药师审核与医师开方是不同责任主体和业务动作。

### 5.9 同意、随访和质量安全

consent.consent 保存同意主体、患者、机构、目的、范围、状态、生效时间、撤回时间、文本版本和法律依据。

consent.consent_evidence 保存签署方式、签署人/代理人、签署时间、文本快照哈希、证据对象引用和验证结果。

care.follow_up_task 保存患者、来源就诊、任务类型、责任人员、计划时间、优先级、状态和升级规则。

quality.safety_event 保存事件类型、发生时间、机构、关联就诊、报告人、风险级别、处置状态和调查记录引用。质量事件访问范围严格控制。

同意撤回不自动删除依法必须保存的病历、审计或法定记录。

## 6. 标准语义与内部字段映射

建议建立以下表：
- standards.standard_registry；
- standards.standard_data_element；
- standards.standard_dataset；
- standards.standard_dataset_element；
- standards.standard_value_set；
- standards.standard_code；
- terminology.code_system；
- terminology.code_concept；
- terminology.concept_mapping；
- standards.element_mapping。

每条映射记录来源标准、版本、数据元标识、内部实体和属性、映射方向、转换逻辑、有损情况、适用场景、验证规则、评审人、证据、映射版本和生效区间。

标准版本升级不得覆盖旧版本代码和映射。历史临床记录必须保留当时使用的代码体系版本。

## 7. 机构隔离与数据库安全

### 7.1 独立部署基线

首选每家医疗机构独立部署：
- 独立数据库实例或数据库；
- 独立密钥和备份策略；
- 独立对象存储桶/前缀及访问策略；
- 独立身份认证配置；
- 独立审计和运维边界。

跨机构协作通过授权的标准化接口完成，不通过共享数据库账号读取对方数据。

### 7.2 多租户部署预留

若未来采用共享数据库：
- 机构敏感业务表必须有 organization_id；
- 对机构范围敏感的表建立 RLS 策略；
- 应用使用非表所有者、非超级用户数据库角色；
- 事务开始时由可信服务端设置机构上下文；
- 连接池防止上下文残留；
- 后台任务、消息消费者和导出任务显式校验机构上下文；
- 跨机构共享使用独立授权服务和审计；
- 定期执行跨租户越权测试。

PostgreSQL RLS 示例（仅为实现提示，必须在真实角色和连接池环境验证）：

    ALTER TABLE encounter.encounter ENABLE ROW LEVEL SECURITY;
    ALTER TABLE encounter.encounter FORCE ROW LEVEL SECURITY;

    CREATE POLICY encounter_org_isolation
    ON encounter.encounter
    USING (
      organization_id =
      NULLIF(current_setting('app.organization_id', true), '')::uuid
    )
    WITH CHECK (
      organization_id =
      NULLIF(current_setting('app.organization_id', true), '')::uuid
    );

不得让客户端直接设置可信数据库会话变量。必须由受信任的服务端事务层设置，并确保事务结束时清理。

### 7.3 数据库账号分权

至少分离 schema migration owner、应用运行账号、只读报表账号、审计写入账号、备份账号和紧急运维账号。

应用运行账号不得拥有 DDL、超级用户或审计删除权限。紧急账号需 MFA、审批、限时授权和全程审计。

## 8. 索引、唯一性与查询策略

建议索引：
- 机构业务表：organization_id + created_at；
- 患者就诊：organization_id + patient_id + started_at DESC；
- 医师排班：organization_id + practitioner_id + start_at；
- 文书查询：organization_id + patient_id + authored_at DESC；
- 待处理任务：organization_id + status + due_at；
- 外部记录：organization_id + source_system_id + external_id 唯一；
- 代码查询：code system + version + code 唯一。

预约时段冲突须通过数据库事务或排他约束处理，不能只依赖前端检查。

患者姓名、手机号和证件号检索应使用受控检索服务和专门索引策略，不建立不受控的明文全文索引。索引须依据真实查询计划和数据规模验证。

## 9. 事务、并发与业务状态

- 临床状态变更使用显式领域命令，不开放任意字段 PATCH。
- 使用乐观锁版本号防止覆盖更新。
- 预约冲突在数据库事务或约束层面处理。
- 文书签署在受控事务中校验版本、权限、内容哈希和状态。
- 处方签署校验接诊关系、医师资格、执业范围和业务状态。
- 外部系统调用采用 Outbox/Inbox、幂等键、消息去重和失败重试。
- 不在数据库事务中长时间等待第三方 HTTP 请求。
- 异步消息提供死信队列、人工重放和对账能力。

## 10. 文件和影像对象存储

数据库只保存文件元数据和受控对象引用，不将大体积影像、视频或扫描件放入普通业务表。

files.file_object 建议字段：
- id、organization_id；
- patient_id、encounter_id（适用时）；
- storage_provider、bucket_or_container、object_key；
- content_type、size_bytes、checksum；
- encryption_key_version、classification；
- created_by、created_at；
- retention_policy_id、scan_status、lifecycle_status。

要求：
- 私有桶/容器，默认拒绝公开访问；
- 通过短时授权 URL 或服务端代理访问；
- 上传进行类型、大小、恶意内容和文件结构校验；
- 对象版本和删除操作留审计；
- 对象存储密钥与数据库密钥分离；
- 备份和生命周期策略按医疗记录类别评审。

## 11. 审计与不可篡改性

审计事件至少包括操作者身份、机构上下文、患者/业务对象受控引用、动作类型和结果、访问目的、时间、来源 IP/设备/会话、请求关联 ID、变更摘要、失败原因和风险标记。

审计表采用追加写入，业务账号无 UPDATE/DELETE 权限。高保证场景采用独立审计服务、WORM/对象锁或外部可信存证，并定期校验哈希链/签名。仅在同一数据库禁止 UPDATE 不能宣称绝对不可篡改。

审计内容不得无差别复制完整病历、身份证件或访问令牌；避免敏感信息进入应用日志。

## 12. 分区、归档和性能演进

- 只有数据量、保留期限和查询模式明确后才对审计、消息、事件等大表实施分区。
- 分区键考虑时间和机构访问模式；不得破坏唯一性和外键完整性。
- 临床记录归档仍须可授权检索，并保留原文、签署证据和版本链。
- 归档前验证可读性、完整性、校验和、恢复流程和法定留存要求。
- 不得仅因数据老旧就自动删除医疗记录。
- 性能优化基于合成数据、执行计划和实际压测。

## 13. 数据库迁移与版本控制

迁移脚本必须纳入版本控制，只追加、不修改已在生产执行的历史迁移；支持迁移前检查和迁移后验证；对大表变更采用分阶段扩展/迁移/收缩策略；明确锁影响、执行时间和回滚方案；记录执行版本、环境、操作者、时间和结果。

禁止未经评审直接在生产数据库手工改表。紧急修复也必须补录迁移脚本和审计记录。

## 14. 备份、恢复与灾难恢复

部署机构必须确定：
- RPO（可接受数据丢失窗口）；
- RTO（恢复服务目标时间）；
- 全量、增量和时间点恢复策略；
- 数据库、对象存储、密钥和配置的一致性备份；
- 备份加密、异地副本和访问权限；
- 定期恢复演练；
- 恢复后数据完整性、文书签名和审计连续性验证。

本规范不虚构统一 RPO/RTO 数值，应由机构业务连续性要求、适用安全要求和资源条件确定，并经演练验证。

## 15. 测试与验收标准

| 编号 | 验收项 | 通过条件 |
|---|---|---|
| DB-001 | 主外键完整性 | 核心关联不存在孤儿记录 |
| DB-002 | 机构隔离 | 不同机构账号无法越权读取/写入 |
| DB-003 | 身份数据保护 | 直接身份信息不以明文暴露于普通业务查询 |
| DB-004 | 患者标识 | 重复标识具备冲突检测和人工核验 |
| DB-005 | 文书版本 | 已签署版本无法被普通业务更新或删除 |
| DB-006 | 文书更正 | 更正产生新版本并保留原签署证据 |
| DB-007 | 处方授权 | 无有效资质或权限不能签署处方 |
| DB-008 | AI 边界 | AI 无法自动提交或签署处方、正式病历 |
| DB-009 | 标准追溯 | 标准代码可追溯代码体系、版本和来源 |
| DB-010 | 并发控制 | 并发更新不会静默覆盖临床数据 |
| DB-011 | 审计 | 关键查询、导出和状态变更均有审计 |
| DB-012 | 文件安全 | 私有文件无法通过未授权公开 URL 访问 |
| DB-013 | 迁移 | 全新部署和升级路径可重复执行 |
| DB-014 | 恢复 | 完成备份恢复演练并验证数据一致性 |
| DB-015 | 互操作 | 外部来源标识和原始版本可追溯 |

验收提供自动化测试报告、测试数据版本、执行环境和失败记录。合成测试数据不得使用真实患者可识别信息。

## 16. 尚待确认事项

1. 试点机构部署形态及是否需要多机构共享实例；
2. 目标 PostgreSQL 版本、云/本地基础设施和高可用方案；
3. 电子签名服务及可信时间戳方案；
4. 机构患者主索引与跨机构患者身份匹配规则；
5. WS/T 363、364 系列正式附件解析后的数据元和代码映射；
6. 电子病历基本数据集、共享文档和属地监管接口映射；
7. 检验、影像和药品目录的正式标准来源及版本；
8. 医疗机构数据控制者、平台受托处理者及第三方服务商责任边界；
9. 数据留存、归档、删除和个人信息主体请求流程；
10. 试点机构 RPO、RTO、容量和性能目标。

## 17. 下一阶段

下一份文档为 11-identity-access-control.md，定义患者、医师、药师、护士、机构管理员、质控人员和平台运维角色；RBAC + ABAC 权限模型；机构成员关系与执业资质判定；患者授权、代理人和监护人访问；就诊上下文、最小必要访问和紧急访问；MFA、会话、设备和认证策略；数据导出、共享、审计、权限回收；越权测试与安全验收。

## 18. 参考文档

- docs/03-domain-model.md
- docs/04-system-architecture.md
- docs/05-api-and-integration-standards.md
- docs/08-standard-traceability-matrix.md
- docs/09-medical-data-dictionary.md
- 国家卫生健康委卫生标准网：https://wsbz.nhc.gov.cn/
- 国家卫生健康委：https://www.nhc.gov.cn/

本设计必须经医疗机构临床、病案、药事、信息安全、数据保护和运维团队评审后才能转为实施基线。
