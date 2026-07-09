app_name = "cryocord_crm"
app_title = "CryoCord CRM"
app_publisher = "Ini Teknologi"
app_description = "CryoCord customer onboarding and storage-agreement workflow for ERPNext"
app_email = "dev@initeknologi.com"
app_license = "mit"

use_json_request_body = True

# CryoCord CRM extends ERPNext CRM modules and reuses standard Customer records.
required_apps = ["erpnext"]

# Installation
after_install = "cryocord_crm.install.after_install"

# Fixtures are version-controlled and synced on `bench migrate`.
# Roles and DocPerms will be added here once DocTypes are implemented.
fixtures = [
	# {
	# 	"dt": "Role",
	# 	"filters": [["name", "in", ["Sales Officer", "Operations Manager"]]],
	# },
	# {
	# 	"dt": "Custom DocPerm",
	# 	"filters": [["parent", "in", ["Sales Officer", "Operations Manager"]]],
	# },
]

# Document Events — wired up when DocTypes are implemented.
# doc_events = {
# 	"Storage Onboarding": {
# 		"validate": "cryocord_crm.cryocord_crm.doctype.storage_onboarding.storage_onboarding.validate",
# 		"before_save": "cryocord_crm.cryocord_crm.doctype.storage_onboarding.storage_onboarding.before_save",
# 	},
# }

# Scripted permission checks — enforced at server level, not UI-only.
# has_permission = {
# 	"Storage Onboarding": "cryocord_crm.cryocord_crm.doctype.storage_onboarding.storage_onboarding.has_permission",
# }

# Scheduler (optional, out of scope for minimum submission)
# scheduler_events = {}

export_python_type_annotations = True
require_type_annotated_api_methods = True
