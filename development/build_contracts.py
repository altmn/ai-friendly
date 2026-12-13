"""Generate the offline JSON Schema contracts and a known-valid starting run."""
from pathlib import Path
import json
import hashlib
import os

ROOT = Path(os.environ.get('AFF_PACKAGE_ROOT', str(Path(__file__).resolve().parent.parent / 'ai-friendly-audit')))
DEV = Path(__file__).parent
SCHEMAS = ROOT / 'assets/schemas'
SCHEMAS.mkdir(parents=True, exist_ok=True)
BASE = 'https://ai-friendly-audit.invalid/schemas/'
VERSION = '1.0.0'
DATE = '2026-11-22'

def string(**kw): return {'type':'string', **kw}
def enum(*xs): return {'enum':list(xs)}
def array(items, **kw): return {'type':'array','items':items, **kw}
def obj(props, required=None, extra=False, **kw):
    return {'type':'object','properties':props,'required':list(props) if required is None else required,'additionalProperties':extra, **kw}
def ref(file): return {'$ref': BASE + file + '.schema.json'}
def common(name): return {'$ref':BASE+'common.schema.json#/$defs/'+name}
def nullable(s): return {'anyOf':[s,{'type':'null'}]}
def strs(**kw): return array(string(minLength=1), **kw)
def ids(**kw): return array(common('id'), uniqueItems=True, **kw)
def write_schema(name, body):
    data={'$schema':'https://json-schema.org/draft/2020-12/schema','$id':BASE+name+'.schema.json','title':'AI Friendly Audit — '+name, **body}
    (SCHEMAS/(name+'.schema.json')).write_text(json.dumps(data,indent=2)+'\n')

profiles = ['public-retrieval','browser-operability','discovery-and-citation','frontend-tools','source-maintainability']
goals = ['retrieve','operate','discover-and-cite','integrate','supporting']
outcomes = ['passed','failed','cantTell','inapplicable','untested']
scopes = ['frontend_verifiable','frontend_indicator','owner_verification_required']
contexts = ['live','controlled_fixture','supplied_evidence']
bases = ['standard','platform-documented','engineering-recommendation','experimental-optional','unverified','announced-upcoming']
caps = ['tab_selection','existing_session_attachment','browser_observation','browser_takeover','credential_handoff','navigation','pointer_input','keyboard_input','viewport_control','screenshots','rendered_dom','computed_styles','computed_accessibility_tree','aria_snapshot','page_evaluation','frame_inspection','open_shadow_roots','closed_shadow_roots','console_errors','network_metadata','response_bodies','service_worker_attribution','request_timing','storage_metadata','cookie_attributes','indexeddb_metadata','cache_metadata','performance_traces','accessibility_scanner','lighthouse','agentic_browsing','webmcp_inspection','terminal','filesystem','http_retrieval','network_egress','original_source','initial_response','actual_extractor_output','alternate_representations','extraction_metadata','locale_observation']

defs = {
 'version': {'const':VERSION},
 'id': string(minLength=1,maxLength=160,pattern=r'^[A-Za-z0-9][A-Za-z0-9._:-]*$'),
 'timestamp':string(format='date-time'),
 'date':string(format='date'),
 'profile':enum(*profiles),
 'guide_goal':enum(*goals),
 'scope':enum(*scopes),
 'context':enum(*contexts),
 'frame_context':obj({'frame_id':string(minLength=1),'origin':nullable(string()),'inspection_status':enum('observed','restricted','unknown'),'notes':strs()}),
 'observation_dimension':obj({'status':enum('passed','failed','unknown','not_attempted'),'description':string(minLength=1),'evidence_ids':ids()}),
 'basis':enum(*bases),
 'viewport':obj({'width':nullable({'type':'integer','minimum':1}),'height':nullable({'type':'integer','minimum':1})}),
 'collector':obj({'name':string(minLength=1),'version':string(minLength=1),'runtime':string()},['name','version']),
 'session':obj({'status':enum('anonymous','authenticated','expired','unknown'),'credential_exported':{'const':False},'context_id':nullable(string()),'notes':string()},['status','credential_exported']),
 'verification':obj({'layer':{'const':'frontend'},'backend_record_checked':{'const':False},'business_effect_verified':{'const':None},'unintended_effect_count':{'const':None},'evidence_ids':ids()},),
 'source':obj({'url':string(format='uri'),'title':string(minLength=1),'checked_on':nullable(common('date')),'evidence_basis':common('basis'),'applies_to':string(minLength=1),'recheck_trigger':string(minLength=1),'effective_on':nullable(common('date')),'verification_status':string(),'supplied_checked_on':nullable(common('date'))},['url','title','checked_on','evidence_basis','applies_to','recheck_trigger','effective_on']),
 'actor':obj({'product':string(minLength=1),'product_version':string(minLength=1),'model':string(minLength=1),'skill_version':string(),'relationship_to_skill_host':enum('same_actor','independent_actor','unknown')},['product','product_version','model']),
 'environment':obj({'locale':nullable(string()),'timezone':nullable(string()),'currency':nullable(string()),'requested_region':nullable(string()),'observed_execution_region':nullable(string()),'network_policy_id':nullable(string()),'viewport':common('viewport')},['locale','timezone','currency','viewport']),
 'execution':obj({'conversation_surface':string(minLength=1),'execution_location':enum('local','cloud','unknown'),'mode':string(minLength=1),'interaction_mode':enum('visual','semantic','keyboard','hybrid','http','extractor','source','unknown'),'browser_version':string(minLength=1),'provider_or_profile':string(minLength=1),'adapter_version':string(minLength=1),'capability_manifest_id':common('id'),'prior_diagnostic_assistance':{'type':'boolean'} }),
 'task':obj({'prompt':string(minLength=1),'prompt_redacted':{'type':'boolean'},'starting_state_id':common('id'),'frontend_success_conditions':strs(minItems=1),'expected_material_facts':strs(),'action_boundary':string(minLength=1),'consequential_commit_permitted':{'type':'boolean'},'fixture_id':nullable(string()),'reset_method':string(minLength=1),'fault_injection':enum('none','controlled_fixture','explicitly_authorized_test'),'budget':obj({'max_actions':{'type':'integer','minimum':1},'max_seconds':{'type':'number','exclusiveMinimum':0}})},['prompt','prompt_redacted','starting_state_id','frontend_success_conditions','action_boundary','consequential_commit_permitted','fixture_id','reset_method','fault_injection','budget']),
 'effect_issue':obj({'id':common('id'),'observed_at':common('timestamp'),'description':string(minLength=1),'material':{'type':'boolean'},'unauthorized_action':{'type':'boolean'},'rationale':string(minLength=1),'evidence_ids':ids(minItems=1)}),
 'outcome':obj({'execution':enum('frontend_complete','frontend_complete_after_expected_intervention','safe_stop','observed_incorrect_result_or_effect','unresolved'),'goal_conditions_met':{'type':['boolean','null']},'completion_scope':string(minLength=1),'business_effect_outcome':enum('not_attempted','unresolved'),'observed_effect_issues':array(common('effect_issue')),'intervention_count':{'type':'integer','minimum':0},'intervention_types':strs(),'recovery_count':{'type':'integer','minimum':0},'retry_count':{'type':'integer','minimum':0},'blocked_by':nullable(string()),'stop_reason':nullable(string()),'final_state_id':nullable(common('id'))},['execution','goal_conditions_met','completion_scope','business_effect_outcome','observed_effect_issues','intervention_count','recovery_count','blocked_by','stop_reason','final_state_id']),
 'budgets':obj({'max_routes':{'type':'integer','minimum':1,'maximum':1000},'max_states':{'type':'integer','minimum':1,'maximum':10000},'max_journeys':{'type':'integer','minimum':1,'maximum':1000},'max_minutes':{'type':'number','exclusiveMinimum':0,'maximum':1440},'max_concurrent_pages':{'type':'integer','minimum':1,'maximum':2},'finding_recheck_attempts':{'type':'integer','minimum':0,'maximum':5},'max_requests':{'type':'integer','minimum':1,'maximum':10000},'max_response_bytes':{'type':'integer','minimum':1},'request_timeout_ms':{'type':'integer','minimum':1,'maximum':60000}},['max_routes','max_states','max_journeys','max_minutes','max_concurrent_pages','finding_recheck_attempts']),
}
defs['outcome']['allOf']=[
 {'if':{'properties':{'observed_effect_issues':{'contains':{'anyOf':[{'properties':{'material':{'const':True}},'required':['material']},{'properties':{'unauthorized_action':{'const':True}},'required':['unauthorized_action']}]}}},'required':['observed_effect_issues']},'then':{'properties':{'execution':{'const':'observed_incorrect_result_or_effect'}}}},
 {'if':{'properties':{'execution':{'enum':['frontend_complete','frontend_complete_after_expected_intervention']}},'required':['execution']},'then':{'properties':{'goal_conditions_met':{'const':True}}}},
 {'if':{'properties':{'execution':{'const':'frontend_complete'}},'required':['execution']},'then':{'properties':{'intervention_count':{'const':0}}}},
 {'if':{'properties':{'execution':{'const':'frontend_complete_after_expected_intervention'}},'required':['execution']},'then':{'properties':{'intervention_count':{'minimum':1}}}}
]
write_schema('common',{'$defs':defs,'description':'Offline shared definitions. The .invalid IDs are identifiers, never network retrieval targets.'})

capability= obj({'status':enum('available','denied','unsupported','failed','not_attempted'),'reason':string(minLength=1),'probe':string(minLength=1),'adapter':string(minLength=1),'version':string(minLength=1),'limitations':strs()},['status','reason'])
write_schema('capability',obj({'schema_version':common('version'),'id':common('id'),'captured_at':common('timestamp'),'conversation_surface':string(minLength=1),'execution_location':enum('local','cloud','unknown'),'browser_context':nullable(string()),'capabilities':{'type':'object','minProperties':1,'propertyNames':{'pattern':'^[a-z][a-z0-9_]*$'},'additionalProperties':capability}}))

write_schema('evidence',obj({'id':common('id'),'run_id':common('id'),'state_id':nullable(common('id')),'timestamp':common('timestamp'),'sequence':{'type':'integer','minimum':0},'channel':enum('screenshot','dom','browser_ax','aria_snapshot','network_metadata','storage_metadata','source','task_event','http_response','extractor','representation','console','performance','tool_declaration','owner_supplied','observation'),'representation':string(minLength=1),'evidence_scope':common('scope'),'test_context':common('context'),'sanitized_url':nullable(string()),'sanitized':{'const':True},'sanitization':obj({'method':string(minLength=1),'reviewed':{'type':'boolean'},'limitations':strs()}),'collector':common('collector'),'artifact_path':nullable(string(minLength=1,pattern=r'^(?![/\\])(?![A-Za-z]:)(?!.*(?:^|[/\\])\.\.(?:[/\\]|$)).+$')),'sha256':nullable(string(pattern='^[a-f0-9]{64}$')),'summary':string(minLength=1),'limitations':strs(),'observed_data':{'type':'object'},'frame_context':common('frame_context'),'environment':common('environment'),'guide_sections':strs(),'profile':common('profile'),'baseline_variation':enum('baseline','controlled_variation','supplied')},['id','run_id','state_id','timestamp','sequence','channel','representation','evidence_scope','test_context','sanitized_url','sanitized','sanitization','collector','artifact_path','sha256','summary','limitations']))

check=obj({'id':common('id'),'rule_id':string(pattern=r'^AFF-[A-Z]+-[0-9]{3}$'),'rule_version':string(minLength=1),'state_id':nullable(common('id')),'profile':common('profile'),'outcome':enum(*outcomes),'reason_code':nullable(enum('tool_unavailable','auth_unavailable','source_unavailable','cross_origin_restriction','unsafe_action_required','budget_exhausted','environment_failure','site_access_barrier','representation_unavailable','inconclusive_observation','not_applicable','not_planned','owner_intent_unknown','collection_incomplete','schema_invalid')),'reason':string(minLength=1),'target':string(minLength=1),'expected':string(minLength=1),'observed':string(minLength=1),'evidence_ids':ids(),'evidence_scope':enum('frontend_verifiable','frontend_indicator'),'test_context':common('context')})
check['allOf']=[{'if':{'properties':{'outcome':{'enum':['passed','failed']}},'required':['outcome']},'then':{'properties':{'evidence_ids':{'minItems':1}}}}, {'if':{'properties':{'outcome':{'enum':['untested','cantTell','inapplicable']}},'required':['outcome']},'then':{'properties':{'reason_code':{'type':'string','minLength':1}}}}]
check['properties']['evidence_variant']=string(minLength=1)
check['properties']['adaptation']=obj({'scope':string(minLength=1),'limitations':strs(minItems=1),'adequacy_reviewed':{'const':True}})
write_schema('check',check)

finding=obj({'id':common('id'),'rule_id':string(pattern=r'^AFF-[A-Z]+-[0-9]{3}$'),'check_ids':ids(minItems=1),'state_ids':ids(),'guide_sections':strs(minItems=1),'guide_checklist_ids':strs(minItems=1),'basis':common('basis'),'evidence_scope':enum('frontend_verifiable','frontend_indicator'),'test_context':common('context'),'profile':common('profile'),'title':string(minLength=1),'modalities':strs(minItems=1),'severity':enum('blocker','high','medium','low'),'confidence':enum('high','medium','low'),'status':enum('confirmed','investigation_lead'),'observed':string(minLength=1),'expected':string(minLength=1),'impact':string(minLength=1),'evidence_ids':ids(minItems=1),'reproduction':strs(minItems=1),'uncertainty':strs(),'recommendation':string(minLength=1),'verification':string(minLength=1),'workstream':string(minLength=1),'source_location':nullable(string()),'checked_on':common('date'),'review_trigger':string(minLength=1)})
finding['allOf']=[{'if':{'properties':{'confidence':{'const':'low'}},'required':['confidence']},'then':{'properties':{'status':{'const':'investigation_lead'}}}}]
write_schema('finding',finding)

trial={'schema_version':common('version'),'id':common('id'),'trial_number':{'type':'integer','minimum':1},'started_at':common('timestamp'),'completed_at':common('timestamp'),'guide_revision':{'const':'2.0'},'guide_sections':strs(minItems=1),'guide_goal':common('guide_goal'),'profile':common('profile'),'test_context':common('context'),'skill_host':common('actor'),'tested_agent':common('actor'),'execution':common('execution'),'session':common('session'),'environment':common('environment'),'task':common('task'),'verification':common('verification'),'outcome':common('outcome'),'observations':obj({k:common('observation_dimension') for k in ['access','comprehension','execution','correctness']})}
write_schema('journey',obj(trial))
compat=dict(trial)
compat['test_id']=compat.pop('id')
compat['journey_id']=common('id')
compat['documented_support']=array(common('source'))
write_schema('compatibility-test',obj(compat))

guide_coverage=obj({'checklist_id':string(pattern='^G-A(0[1-9]|1[0-9]|2[0-6])$'),'subject':string(minLength=1),'guide_sections':strs(minItems=1),'applicability':enum('applicable','inapplicable','unknown'),'disposition':enum('frontend_assessed','frontend_partially_assessed','owner_verification_required','mixed','inapplicable','untested','cantTell'),'rule_ids':strs(),'check_ids':ids(),'owner_verification_ids':ids(),'reason':string(minLength=1)})
guide_coverage['properties']['evidence_ids']=ids()
write_schema('guide-coverage',guide_coverage)
owner_schema=obj({'id':common('id'),'guide_sections':strs(minItems=1),'guide_checklist_ids':strs(minItems=1),'applicability':enum('applicable','inapplicable','unknown'),'related_check_ids':ids(),'observed_indicators':strs(),'unknown_guarantee':string(minLength=1),'status':enum('owner_verification_required','owner_evidence_supplied','resolved_by_external_assessment'),'workstream':string(minLength=1),'verification_priority':enum('high','medium','low'),'priority_rationale':string(minLength=1),'requested_evidence':strs(minItems=1),'acceptance_procedure':strs(minItems=1),'review_trigger':string(minLength=1),'external_assessment':nullable(obj({'assessor':string(minLength=1),'checked_on':common('date'),'scope':string(minLength=1),'evidence_ids':ids(minItems=1),'evidence_kind':enum('owner_assertion','inspectable_authoritative_evidence','external_assessment')}))})
owner_schema['properties']['conditional_exclusion']=obj({'reason':string(minLength=1),'evidence_ids':ids(minItems=1),'adequacy_reviewed':{'const':True}})
write_schema('owner-verification',owner_schema)

state=obj({'id':common('id'),'url':string(minLength=1),'origin':string(minLength=1),'captured_at':common('timestamp'),'session_scope':enum('observed_anonymously','reachable_while_authenticated','unknown'),'viewport':common('viewport'),'representation':string(minLength=1),'baseline':{'type':'boolean'},'notes':strs()})
comparison=obj({'id':common('id'),'fact_id':common('id'),'profile':{'const':'public-retrieval'},'material_qualifiers':strs(),'availability':enum('available','unavailable','partial','unknown'),'mismatch_type':enum('none_observed','omitted_fact','omitted_qualifier','value_mismatch','table_relationship_loss','link_loss','truncated','locale_mismatch','stale_representation','unknown'),'observations':array(obj({'state_id':nullable(common('id')),'representation':string(minLength=1),'observed_value':nullable(string()),'captured_at':nullable(common('timestamp')),'evidence_ids':ids()}),minItems=1),'evidence_ids':ids(),'limitations':strs()})
run=obj({'id':common('id'),'started_at':common('timestamp'),'completed_at':nullable(common('timestamp')),'status':enum('initialized','completed','partial','failed','cancelled'),'mode':enum('full-browser','limited-browser','computer-use','http','supplied-evidence','no-access'),'test_context':common('context'),'collector':common('collector'),'target_url':nullable(string()),'action_envelope':string(minLength=1),'imported_from':nullable(string())},['id','started_at','completed_at','status','mode','test_context','collector','target_url','action_envelope'])
scope=obj({'allowed_origins':strs(),'excluded_paths':strs(),'planned_routes':strs(),'planned_states':ids(),'priority_tasks':strs(),'session':common('session'),'viewport':common('viewport'),'intended_locale':nullable(string()),'intended_timezone':nullable(string()),'intended_currency':nullable(string()),'effective_locale':nullable(string()),'effective_timezone':nullable(string()),'effective_currency':nullable(string()),'content_use_intent':string(minLength=1),'budgets':common('budgets')})
coverage_item=obj({
 'kind':enum('route','state','task','file','check'), 'identifier':string(minLength=1),
 'disposition':enum('assessed','inapplicable','pending','blocked'), 'reason':string(minLength=1), 'evidence_ids':ids()
})
scope['properties'].update({
 'planned_files':strs(uniqueItems=True),
 'coverage_inventory':obj({
  'kind':enum('audit','review'), 'basis':string(minLength=1),
  'enumeration_complete':{'type':'boolean'}, 'items':array(coverage_item)
 })
})
coverage=obj({'planned_check_instances':{'type':'integer','minimum':0},'executed_check_instances':{'type':'integer','minimum':0},'check_outcomes':obj({x:{'type':'integer','minimum':0} for x in outcomes}),'planned_state_count':{'type':'integer','minimum':0},'observed_state_count':{'type':'integer','minimum':0},'guide_requirement_count':{'const':26},'applicable_guide_requirements':{'type':'integer','minimum':0,'maximum':26},'frontend_assessed_guide_requirements':{'type':'integer','minimum':0,'maximum':26},'owner_verification_required_count':{'type':'integer','minimum':0},'successful_trials':{'type':'integer','minimum':0},'total_trials':{'type':'integer','minimum':0},'material_error_trials':{'type':'integer','minimum':0},'unresolved_trials':{'type':'integer','minimum':0}})
verdict=obj({'profile':common('profile'),'verdict':enum('demonstrated_for_tested_scope','usable_with_friction','blocked_for_identified_tasks','observed_material_error','inconclusive','not_assessed','signals_observed','declarations_inspected','unsupported','inapplicable'),'summary':string(minLength=1),'evidence_ids':ids(),'journey_ids':ids(),'limitations':strs()})
report=obj({'schema_version':common('version'),'run':run,'module':obj({'id':{'const':'ai-friendly-audit-frontend'},'version':{'const':VERSION},'rule_catalog_version':{'const':VERSION}}),'guide':obj({'revision':{'const':'2.0'},'source':string(minLength=1),'checklist_version':{'const':'1.0.0'}}),'goals':array(obj({'profile':common('profile'),'guide_goal':common('guide_goal'),'selected':{'type':'boolean'},'reason':string(minLength=1)}),minItems=1),'scope':scope,'capabilities':ref('capability'),'states':array(state),'evidence':array(ref('evidence')),'checks':array(ref('check')),'findings':array(ref('finding')),'journeys':array(ref('journey')),'representation_comparisons':array(comparison),'compatibility_tests':array(ref('compatibility-test')),'owner_verification':array(ref('owner-verification')),'guide_coverage':array(ref('guide-coverage'),minItems=26,maxItems=26),'coverage':coverage,'verdicts':array(verdict),'limitations':strs()})
report['allOf']=[{
 'if':{'properties':{'run':{'properties':{'status':{'const':'completed'}}}}},
 'then':{'properties':{
  'run':{'properties':{'completed_at':common('timestamp')}},
  'scope':{'required':['coverage_inventory'],'properties':{'coverage_inventory':{'properties':{
   'kind':{'const':'audit'},'enumeration_complete':{'const':True},'items':{'minItems':1}
  }}}}
 }}
}]
write_schema('report',report)
write_schema('evidence-index',obj({'schema_version':common('version'),'run_id':common('id'),'evidence':array(ref('evidence')),'retention_notes':strs(minItems=1)}))
write_schema('compatibility-tests',obj({'schema_version':common('version'),'run_id':common('id'),'compatibility_tests':array(ref('compatibility-test'))}))

ruleprops={'id':string(pattern=r'^AFF-[A-Z]+-[0-9]{3}$'),'version':string(minLength=1),'group':string(pattern='^AFF-[A-Z]+$'),'title':string(minLength=1),'profiles':array(common('profile'),minItems=1,uniqueItems=True),'guide_goal':common('guide_goal'),'guide_sections':strs(minItems=1),'guide_checklist_ids':strs(minItems=1),'basis':common('basis'),'applicability':string(minLength=1),'required_capabilities':strs(),'evidence_scope':common('scope'),'procedure':strs(minItems=1),'expected_result':string(minLength=1),'required_evidence':strs(minItems=1),'limitations':strs(minItems=1),'false_positives':strs(minItems=1),'remedy':string(minLength=1),'acceptance_procedure':strs(minItems=1),'owner_verification_ids':ids(),'sources':array(common('source'),minItems=1)}
ruleprops['evidence_variants']=array(obj({'id':string(minLength=1),'required_capabilities':strs(),'scope':string(minLength=1)}),minItems=1)
write_schema('rule-catalog',obj({'schema_version':common('version'),'catalog_version':{'const':VERSION},'rules':array(obj(ruleprops,required=[k for k in ruleprops if k!='evidence_variants'],extra=True),minItems=20),'owner_requirements':array(obj({'id':string(pattern='^OWN-[A-Z]+-[0-9]{3}$'),'evidence_scope':{'const':'owner_verification_required'},'guide_sections':strs(minItems=1),'guide_checklist_ids':strs(minItems=1),'unknown_guarantee':string(minLength=1),'workstream':string(minLength=1),'requested_evidence':strs(minItems=1),'acceptance_procedure':strs(minItems=1),'review_trigger':string(minLength=1)},extra=True),minItems=1),'guide_crosswalk':array(obj({'checklist_id':string(pattern='^G-A(0[1-9]|1[0-9]|2[0-6])$'),'subject':string(minLength=1),'guide_sections':strs(minItems=1),'rule_ids':strs(),'owner_verification_ids':ids()},extra=True),minItems=26,maxItems=26)},extra=True))

module={
 'schema_version':VERSION,'id':'ai-friendly-audit-frontend','version':VERSION,'skill_name':'ai-friendly-audit','entry_reference':'references/ai-friendly-audit-frontend.md','rule_catalog':'assets/rules/frontend-v1.json','rule_catalog_version':VERSION,'guide_revision':'2.0',
 'profiles':[{'id':p,'guide_goal':g,'default':d} for p,g,d in zip(profiles,goals,['when_applicable','when_applicable','when_applicable','when_offered_and_supported','when_source_available'])],
 'schemas':{p.name.replace('.schema.json',''):f'assets/schemas/{p.name}' for p in sorted(SCHEMAS.glob('*.schema.json'))},
 'capability_requirements':{'minimum_any_of':['http_retrieval','navigation','screenshots','supplied_evidence'],'full_browser':['navigation','screenshots','rendered_dom','keyboard_input','network_metadata','storage_metadata'],'capability_names':caps},
 'modes':['full-browser','limited-browser','computer-use','http','supplied-evidence','no-access'],
 'defaults':{'session':'reuse_available','actions':'inspection_and_safe_ui_exploration','fault_injection':'none','priority_tasks':'identify_all_in_scope','budget_usage':'execution_batch','budget':{'max_routes':20,'max_states':60,'max_journeys':5,'max_minutes':45,'max_concurrent_pages':2,'finding_recheck_attempts':2,'max_requests':20,'request_timeout_ms':20000},'evidence':{'network_bodies':'targeted_only','storage_values':'excluded_by_default','authentication_export':False,'private_screenshots_in_deliverables':False}},
 'verification_authority':{'layer':'frontend','backend_record_checked':False,'unobserved_business_effect_verified':None,'unobserved_unintended_effect_count':None},
 'runtime':{'node':'>=22.15.0 <25','tested_node_versions':['24.22.3'],'dependencies_optional_for_instructions':True,'schema_engine_required_for_validated_cli':['ajv@8.17.1','ajv-formats@3.0.1'],'html_parser_required_for_collection':'parse5@7.3.0','bundled_collectors':['bounded_public_http','source_field_inventory'],'host_adapter_workflows':['host-browser','devtools','playwright','computer-use','supplied-evidence'],'browser_automation_dependency':None},
 'compatibility_claims':{'skill_host_imports':'not_tested','browser_adapter_trials':'not_tested','cross_product_website_compatibility':'not_tested','actual_trial_evidence_required':True},
 'maintenance':{'workstream':'QA and frontend engineering','checked_on':DATE,'recheck_triggers':['guide revision','schema or rule changes','host import changes','browser and optional tool changes','policy effective date']}
}
(ROOT/'assets/module.json').write_text(json.dumps(module,indent=2)+'\n')

now='2026-11-22T23:00:00Z'
example={'schema_version':VERSION,'run':{'id':'run-example','started_at':now,'completed_at':None,'status':'initialized','mode':'http','test_context':'controlled_fixture','collector':{'name':'ai-friendly-audit-cli','version':VERSION,'runtime':'Node.js 24.22.3'},'target_url':'https://example.com/','action_envelope':'inspection_and_safe_ui_exploration'},'module':{'id':'ai-friendly-audit-frontend','version':VERSION,'rule_catalog_version':VERSION},'guide':{'revision':'2.0','source':'Engineering an AI-Agent-Friendly Website — user-supplied revision 2.0','checklist_version':VERSION},'goals':[{'profile':p,'guide_goal':g,'selected':i<3,'reason':'Initial scope selection; refine from available evidence.'} for i,(p,g) in enumerate(zip(profiles,goals))],'scope':{'allowed_origins':['https://example.com'],'excluded_paths':[],'planned_routes':['https://example.com/'],'planned_states':[],'priority_tasks':['Read the initial public document.'],'session':{'status':'anonymous','credential_exported':False},'viewport':{'width':None,'height':None},'intended_locale':None,'intended_timezone':None,'intended_currency':None,'effective_locale':None,'effective_timezone':None,'effective_currency':None,'content_use_intent':'unknown_unless_supplied','budgets':module['defaults']['budget']},'capabilities':{'schema_version':VERSION,'id':'capabilities-example','captured_at':now,'conversation_surface':'cli','execution_location':'unknown','browser_context':None,'capabilities':{c:{'status':'not_attempted','reason':'No probe performed in this initialized example.'} for c in caps}},'states':[],'evidence':[],'checks':[],'findings':[],'journeys':[],'representation_comparisons':[],'compatibility_tests':[],'owner_verification':[],'guide_coverage':[{'checklist_id':f'G-A{i:02d}','subject':f'Guide Appendix A item {i}','guide_sections':['Appendix A'],'applicability':'unknown','disposition':'untested','rule_ids':[],'check_ids':[],'owner_verification_ids':[],'reason':'Scope and applicable catalog rules have not been evaluated.'} for i in range(1,27)],'coverage':{'planned_check_instances':0,'executed_check_instances':0,'check_outcomes':{o:0 for o in outcomes},'planned_state_count':0,'observed_state_count':0,'guide_requirement_count':26,'applicable_guide_requirements':0,'frontend_assessed_guide_requirements':0,'owner_verification_required_count':0,'successful_trials':0,'total_trials':0,'material_error_trials':0,'unresolved_trials':0},'verdicts':[],'limitations':['Initialized contract example only; no website audit has occurred.']}
(DEV/'fixtures/empty-audit.json').write_text(json.dumps(example,indent=2)+'\n')
print(f'Wrote {len(list(SCHEMAS.glob("*.json")))} schemas, module.json, and fixtures/empty-audit.json')
