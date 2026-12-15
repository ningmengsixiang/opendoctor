# OpenDoctor 医疗业务领域模型

- 文档编号：OD-ARCH-DOM-001
- 版本：1.0.0-draft
- 状态：架构基线草案，待临床、病案、药事、信息安全专家评审

## 1. 建模目标

建立能够支持医疗机构依法开展业务、患者连续服务、医务人员协作、医疗质量管理和机构自治的数据领域模型。模型必须表达：谁在什么医疗机构、以什么身份、在何种授权范围内实施了什么业务行为；一次就诊如何经过申请、筛查、接诊、记录、签署、处置和结束；病历、医嘱、处方如何创建、修改、签署、归档和追溯；机构间数据如何隔离和依法共享；AI 辅助内容如何与医师最终确认内容区分。

## 2. 核心领域边界

| 领域 | 主要职责 | 典型对象 |
|---|---|---|
| 机构组织域 | 机构、院区、科室、执业范围 | Organization、Site、Department、PracticeScope |
| 身份与访问域 | 用户、人员档案、机构成员、角色权限 | User、Practitioner、Membership、Role |
| 患者主数据域 | 患者身份、就诊人、监护关系 | Patient、RelatedPerson、PatientIdentifier |
| 医疗服务目录域 | 服务项目、医生排班、服务规则 | Service、Schedule、Availability |
| 就诊业务域 | 预约、申请、筛查、接诊、处置 | Appointment、Encounter、Triage |
| 临床记录域 | 病历、诊断、观察、医嘱、处方 | ClinicalDocument、Condition、Order |
| 药事域 | 处方审核、药师意见、调配状态 | PrescriptionReview、Dispense |
| 连续照护域 | 随访、转诊、照护计划 | CarePlan、FollowUp、Referral |
| 质量与安全域 | 质控、投诉、不良事件、整改 | QualityReview、Complaint、SafetyEvent |
| 互操作集成域 | HIS/EMR/LIS/PACS/监管接口 | IntegrationEndpoint、Message、Mapping |
| 审计与合规域 | 访问、操作、授权、签署、导出 | AuditEvent、Consent、AccessGrant |
| AI 辅助域 | AI 任务、输出草稿、模型版本、人工复核 | AIAssistanceTask、AIArtifact、HumanReview |

## 3. 多机构数据归属原则

V1.0 采用机构级数据隔离模型。每条机构业务数据必须有明确的 organization_id。公共字典和软件配置应与机构医疗数据分开。

- 首批试点优先支持单机构独立部署。
- 多租户模式必须经过租户隔离威胁建模、自动化越权测试和独立安全评审。
- 用户可有多个机构成员关系，但每次业务操作必须明确当前机构上下文和有效授权。
- 跨机构协作必须通过专门业务流程和授权，不得将多机构成员关系等同于患者数据互通。
- 平台运维账号默认无权访问患者病历明文。

| 数据对象 | 归属规则 |
|---|---|
| Patient | 在机构范围内建立患者主索引；跨机构匹配需单独授权和可信匹配机制 |
| Encounter | 必须归属于实际提供诊疗服务的机构 |
| ClinicalDocument | 归属于产生记录的机构和就诊，保留责任医务人员 |
| Practitioner | 人员主档与机构执业关系分离；资质、执业范围、机构授权分别记录 |
| Appointment | 归属于提供服务的机构和科室/服务单元 |
| Prescription / Order | 归属于具体就诊和有权签署人员 |
| Consent | 记录同意主体、代表关系、告知版本、用途、时间和撤回情况 |
| AuditEvent | 记录发生机构、操作者、资源、行为、结果和时间 |
| AIArtifact | 关联任务、模型/提示词版本、来源记录、复核人和最终采纳状态 |

## 4. 核心实体定义

以下为逻辑模型，不等同于最终物理数据库表。主键使用不可预测的内部 ID；证件号等标识应分开保存并实施访问控制。

### 4.1 机构与组织

**Organization**
- id
- organization_type
- legal_name / display_name
- license_identifier（受控存储）
- license_valid_from / license_valid_to
- jurisdiction_code
- status

**OrganizationCredential**
- id、organization_id、credential_type
- credential_number（受控存储）、issuer
- valid_from、valid_to
- verification_status、verified_by、verified_at
- evidence_document_ref

**Department**
- id、organization_id、parent_department_id
- name、department_code、status

**PracticeScope**
- id、organization_id、scope_code、scope_name
- effective_from、effective_to、approval_reference、status

机构资质、诊疗范围必须支持版本化、到期提醒、暂停和历史追溯。管理员勾选不能代替资质核验。

### 4.2 用户、医务人员与机构成员关系

**User**：id、login_identifier、authentication_status、account_status、created_at、last_authenticated_at。

**Practitioner**：id、user_id、name、practitioner_type、identity_verification_status、professional_title、credential_status。

**PractitionerCredential**：id、practitioner_id、credential_type、credential_identifier_ref、registration_scope、registration_location、valid_from、valid_to、verification_source、verification_status、verified_at。

**OrganizationMembership**：id、organization_id、user_id、practitioner_id、department_id、membership_type、status、effective_from、effective_to。

**PractitionerAuthorization**：id、organization_id、practitioner_id、permission_scope、service_scope、granted_by、granted_at、expires_at、revoked_at、status。

执业资质核验、机构聘用/多点执业关系、机构内部授权和系统角色权限必须分开建模，不能用单一 role 字段代替医疗执业资格判断。

### 4.3 患者与就诊人

**Patient**：id、organization_id、patient_number、name、date_of_birth、sex_at_birth（按业务必要性采集）、contact_reference、identity_status、merged_into_patient_id、created_at。

**PatientIdentifier**：id、patient_id、identifier_type、identifier_value_ref、issuer、verification_status、verified_at。

**RelatedPerson**：id、organization_id、name、contact_reference、identity_verification_status。

**PatientRelationship**：id、patient_id、related_person_id、relationship_type、legal_authority_type、evidence_reference、effective_from、effective_to、status。

证件号码、手机号和联系方式应与业务主表分离，采用加密、令牌化或受控引用。不得将其放入 URL、普通日志或公开 API 资源 ID。

### 4.4 服务申请、预约与就诊

**Appointment**：id、organization_id、patient_id、department_id、practitioner_id、service_type、scheduled_start、scheduled_end、status、cancellation_reason。

**ServiceRequest**：id、organization_id、patient_id、requested_service、request_channel、requested_at、status、eligibility_result_ref。

**Encounter**：id、organization_id、patient_id、appointment_id、encounter_type、service_mode、practitioner_id、department_id、started_at、ended_at、status、disposition、clinical_scope_version。

Encounter 是一次具体医疗服务活动的核心聚合根。就诊产生的临床记录、诊断、医嘱、处方和随访应关联 encounter_id。状态流转由服务端状态机控制。

建议状态：requested → eligibility_check → awaiting_consent → queued → in_progress → awaiting_signature → completed / referred / cancelled / rejected。转换条件需经临床流程评审固化，终止状态不得由普通更新接口直接改回进行中。

### 4.5 知情同意

**Consent**：id、organization_id、patient_id、encounter_id、consent_type、notice_version、notice_content_hash、subject_type、representative_id、purpose、granted_at、withdrawn_at、evidence_reference、status。

不同目的的授权应分别表达，不能把隐私政策勾选、互联网诊疗知情同意、监护人代理同意和科研授权合并成一个布尔字段。撤回同意后的处理方式应按具体法律依据和业务要求定义。

### 4.6 临床记录

**ClinicalDocument**：id、organization_id、patient_id、encounter_id、document_type、document_status、author_practitioner_id、authored_at、signed_at、signer_id、version、supersedes_document_id、content_reference、content_hash、amendment_reason。

**ClinicalObservation**：id、organization_id、patient_id、encounter_id、observation_code、value、unit、effective_at、performer_id、source_reference。

**Condition**：id、organization_id、patient_id、encounter_id、code_system、code、display、clinical_status、verification_status、recorder_id、recorded_at。

临床文书采用草稿、待签署、已签署、已归档等受控状态。签署后的修改应通过更正/补充产生新版本，保留原始内容、修改原因和责任人，不允许覆盖历史记录。

### 4.7 医嘱、处方与药事

**ServiceOrder**：id、organization_id、patient_id、encounter_id、order_type、order_status、requester_id、authored_at、signed_at。

**MedicationRequest**：id、organization_id、patient_id、encounter_id、prescriber_id、medication_catalog_ref、dosage_instruction、quantity、route、duration、status、signed_at。

**PrescriptionReview**：id、organization_id、medication_request_id、reviewer_id、review_result、review_reason、reviewed_at。

**DispenseRecord**：id、organization_id、medication_request_id、dispensing_organization_ref、dispense_status、dispensed_at、external_reference。

处方权限、药师审核、药品目录、供应和配送应按机构业务与适用法规配置。V1.0 可先建立处方和审核接口，不预设平台自营药品销售或配送。

### 4.8 随访、投诉与医疗质量

**CarePlan**：id、organization_id、patient_id、encounter_id、owner_practitioner_id、plan_status、plan_content_ref。

**FollowUpTask**：id、organization_id、patient_id、encounter_id、assigned_to、due_at、channel、status、outcome_ref。

**Complaint**：id、organization_id、patient_id、encounter_id、category、description_ref、received_at、assigned_to、status、resolution_ref。

**SafetyEvent**：id、organization_id、encounter_id、event_type、severity、occurred_at、reported_by、response_status、review_reference。

**QualityReview**：id、organization_id、encounter_id、review_type、reviewer_id、findings_ref、score、reviewed_at、status。

质量问题必须形成发现、分派、整改、复核和关闭闭环。

### 4.9 AI 辅助记录

**AIAssistanceTask**：id、organization_id、encounter_id、requested_by、use_case、model_provider、model_version、prompt_template_version、input_reference、started_at、completed_at、status、risk_level。

**AIArtifact**：id、task_id、artifact_type、output_reference、output_hash、generated_at、adoption_status。

**HumanReview**：id、artifact_id、reviewer_id、review_action、edited_output_reference、reviewed_at、final_resource_id。

AI 产物必须与正式医疗记录分离。只有经过授权医务人员审阅并执行正式记录创建/签署流程后，内容才可进入正式病历。完整模型输入输出是否保存，应按最小必要原则评估。

## 5. 关系概览

- Organization 1:N Department、OrganizationMembership
- Practitioner 1:N PractitionerCredential、PractitionerAuthorization
- Patient 1:N Appointment、Encounter、Consent
- Encounter 1:N ClinicalDocument、Condition、ClinicalObservation、ServiceOrder、MedicationRequest
- MedicationRequest 1:N PrescriptionReview
- Encounter 1:N FollowUpTask、QualityReview、SafetyEvent
- AIAssistanceTask 1:N AIArtifact
- AIArtifact 1:N HumanReview

所有关系均需定义机构范围、唯一约束、归档策略和访问控制。

## 6. 通用数据治理字段

机构业务表建议统一具备 id、organization_id、created_at、created_by、updated_at、updated_by、record_status、version。临床记录、签署、授权和审计等特殊对象必须使用各自领域状态与防篡改策略，不能仅依赖通用更新时间字段。

## 7. 数据安全要求

- 证件号、联系方式、病历、诊断和处方等字段分类分级。
- 敏感字段不得写入普通应用日志、错误追踪或分析平台。
- 机构范围校验必须在服务端和数据访问层实施。
- 机构管理员、平台运维、开发者和审计人员权限分离。
- 生产数据访问需审批、限时授权和审计。
- 生产数据不得直接复制到开发、测试或演示环境。
- 数据保留、归档、删除和导出应按适用法规和机构制度制定。

## 8. 标准映射策略

可评估采用 HL7 FHIR 作为互操作映射参考，例如 Patient、Practitioner、Organization、Encounter、Consent、Condition、Observation、MedicationRequest、DocumentReference、AuditEvent。FHIR 映射不要求内部数据库照搬资源结构，也不能替代中国现行医疗卫生信息标准、属地监管接口和机构数据字典。应建立内部领域模型与外部标准的映射层并管理版本。

## 9. 待确认事项

- 患者主索引按单机构还是区域协同模式建设。
- 医疗文书类型、签名规范、归档与保存期限。
- 中医诊疗信息、辨证论治、方剂和中药处方扩展模型。
- 检验、检查、影像和外部报告的引用与存储边界。
- 处方审核、电子签名和药品流转的机构及属地接口。
- 机构独立部署与多租户模式的数据隔离差异。
