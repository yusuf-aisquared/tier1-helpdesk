import json
import random
import os

# ==========================================
# 1. KNOWLEDGE BASE TICKETS (1000 RECORDS)
# ==========================================

BASES = ["Fort Cavazos", "the Pentagon", "Fort Liberty", "Camp Humphreys", "Fort Campbell", "Fort Drum", "JBLM", "Fort Stewart"]
SYMPTOMS = ["Screen freezes completely", "Submit button is greyed out", "My data is missing", "It times out after 5 minutes", "I keep getting kicked out", "Page will not load"]
ERRORS = ["HR-404", "SYS-909", "Timeout", "VAL-002", "AUTH-101", "DB-503", "SEC-99"]
DAYS = ["2", "4", "7", "14", "30", "60"]
BROWSERS = ["Edge", "Chrome", "Firefox", "Safari"]
# NEW: Systems added for Graph Tier 1 Clustering
SYSTEMS = ["DS Logon", "Transitions Module", "myPay", "DTMS", "ATRRS", "iPERMS", "IPPS-A Portal"]

# 50 Distinct IPPS-A / HR / Pay Templates for massive variation
PROBLEM_TEMPLATES = [
    # Access/Login (10)
    {"cat": "Access/Login", "desc": "Receiving 'Invalid Credential' error when accessing {system} via DS Logon. {symptom}.", "res": "1. Verify DS Logon is active. 2. Direct to DS Logon portal to reset password.", "sop": "sop/ds-logon-reset"},
    {"cat": "Access/Login", "desc": "{system} looping back to login screen after CAC PIN entry in {browser}.", "res": "1. Clear browser cache/cookies. 2. Ensure 'Authentication' certificate is selected.", "sop": "sop/cac-loop-fix"},
    {"cat": "Access/Login", "desc": "Account locked in {system} after multiple failed attempts. Error code: {error}.", "res": "1. Unlock account in ADUC. 2. Reset CAC PIN at RAPIDS station if needed.", "sop": "sop/account-unlock"},
    {"cat": "Access/Login", "desc": "SAML Single Sign-On failure when routing from myPay to {system}. {symptom}.", "res": "1. Verify SSO token expiration. 2. Instruct user to use incognito mode.", "sop": "sop/sso-failure"},
    {"cat": "Access/Login", "desc": "Elevated HR Pro access denied in {system}. System says 'Unauthorized' in {browser}.", "res": "1. Verify subcategory provisioning in access request. 2. Escalate to Security Admin.", "sop": "sop/hr-pro-access"},
    {"cat": "Access/Login", "desc": "Unable to log in to {system} using mobile device. {symptom}.", "res": "1. Verify mobile browser compatibility. 2. Ensure mobile CAC reader is supported.", "sop": "sop/mobile-login"},
    {"cat": "Access/Login", "desc": "Session in {system} expires immediately upon login. Times out after 0 seconds.", "res": "1. Check for duplicate active sessions. 2. Force logout backend.", "sop": "sop/session-timeout"},
    {"cat": "Access/Login", "desc": "Blank screen in {system} after accepting DOD warning banner in {browser}.", "res": "1. Disable strict tracking prevention in {browser}. 2. Refresh page.", "sop": "sop/blank-screen-banner"},
    {"cat": "Access/Login", "desc": "CAC not recognized by the {system} middleware. {symptom}.", "res": "1. Re-publish certificates to GAL. 2. Restart ActivClient.", "sop": "sop/middleware-cert"},
    {"cat": "Access/Login", "desc": "User disabled in {system} due to {days} days of inactivity.", "res": "1. Submit account reactivation PAR. 2. Complete cyber awareness challenge.", "sop": "sop/inactivity-reactivation"},

    # Absence/Leave (10)
    {"cat": "Absence/Leave", "desc": "Absence request stuck in 'Pending Approval' in {system} for {days} days.", "res": "1. Check workflow routing. 2. Escalate to Tier 2 for workflow reset.", "sop": "sop/workflow-routing-error"},
    {"cat": "Absence/Leave", "desc": "Unable to submit ordinary leave in {system}. Error {error} regarding insufficient balance.", "res": "1. Verify current balance. 2. Submit PAR for balance correction.", "sop": "sop/leave-balance-error"},
    {"cat": "Absence/Leave", "desc": "Convalescent leave not deducting correctly from total balance in {system}.", "res": "1. Verify medical documentation attached. 2. Check absence type configuration.", "sop": "sop/convalescent-leave"},
    {"cat": "Absence/Leave", "desc": "Supervisor unable to approve leave request in {system}. {symptom}.", "res": "1. Verify supervisor's routing role. 2. Reassign approval to alternate.", "sop": "sop/supervisor-approval-fix"},
    {"cat": "Absence/Leave", "desc": "Emergency leave request failing validation in {system}. Error: {error}.", "res": "1. Ensure Red Cross message number is included. 2. Bypass standard routing.", "sop": "sop/emergency-leave"},
    {"cat": "Absence/Leave", "desc": "Leave overlapping with previous request in {system}. Cannot submit.", "res": "1. Cancel original overlapping request. 2. Resubmit new dates.", "sop": "sop/overlap-leave"},
    {"cat": "Absence/Leave", "desc": "Chargeable leave days calculating incorrectly across a weekend in {system}.", "res": "1. Verify duty day configuration in user profile. 2. Manually adjust chargeable days.", "sop": "sop/weekend-leave-calc"},
    {"cat": "Absence/Leave", "desc": "Terminal leave PAR rejected by {system}. {symptom}.", "res": "1. Ensure separation orders are generated first. 2. Re-route to Transitions.", "sop": "sop/terminal-leave"},
    {"cat": "Absence/Leave", "desc": "Paternity/Maternity leave quota not updating in {system} after birth event.", "res": "1. Ensure birth certificate is uploaded to DEERS. 2. Sync DEERS to IPPS-A.", "sop": "sop/parental-leave-sync"},
    {"cat": "Absence/Leave", "desc": "User trying to recall an approved leave request in {system} but {symptom}.", "res": "1. S1 must manually revoke the absence. 2. System will credit days back.", "sop": "sop/revoke-absence"},

    # Pay/Benefits (10)
    {"cat": "Pay/Benefits", "desc": "BAH rate incorrect on LES after PCS to {base}. Not syncing with {system}.", "res": "1. Verify zip code on orders. 2. Route to HR Pro for manual pay correction.", "sop": "sop/bah-correction"},
    {"cat": "Pay/Benefits", "desc": "Cannot download LES from {system} in {browser}. Pop-up blocked.", "res": "1. Disable pop-up blockers in {browser}. 2. Verify PDF reader installed.", "sop": "sop/les-download-fix"},
    {"cat": "Pay/Benefits", "desc": "Special duty assignment pay (SDAP) dropped off payroll in {system} for {days} days.", "res": "1. Check SDAP order expiration. 2. Unit must submit new PAR.", "sop": "sop/sdap-recertification"},
    {"cat": "Pay/Benefits", "desc": "Family Separation Allowance (FSA) not paying out in {system} during deployment.", "res": "1. Verify DD Form 1561 is processed. 2. Check TCS orders.", "sop": "sop/fsa-payout"},
    {"cat": "Pay/Benefits", "desc": "Hazardous Duty Incentive Pay (HDIP) missing from end of month pay in {system}.", "res": "1. Ensure jump/flight logs are synced. 2. Submit pay inquiry.", "sop": "sop/hdip-missing"},
    {"cat": "Pay/Benefits", "desc": "Thrift Savings Plan (TSP) contribution percentage not updating in {system}. Error {error}.", "res": "1. Allow 1-2 pay cycles for TSP sync. 2. Verify myPay input.", "sop": "sop/tsp-sync-delay"},
    {"cat": "Pay/Benefits", "desc": "Clothing allowance did not deposit in {system} on anniversary date.", "res": "1. Check anniversary date in system. 2. Submit missing pay PAR.", "sop": "sop/clothing-allowance"},
    {"cat": "Pay/Benefits", "desc": "State tax exemption dropped in {system}. Being taxed for wrong state.", "res": "1. Upload DD Form 2058. 2. HR Pro must update tax jurisdiction.", "sop": "sop/state-tax-fix"},
    {"cat": "Pay/Benefits", "desc": "Bonus installment failed to pay out. Not showing in {system}. {symptom}.", "res": "1. Verify bonus contract in iPERMS. 2. Route to retention NCO.", "sop": "sop/bonus-installment"},
    {"cat": "Pay/Benefits", "desc": "Debt collection taking too high a percentage of pay in {system}.", "res": "1. Direct to DFAS for debt schedule adjustment. 2. Submit hardship waiver.", "sop": "sop/debt-collection-dfas"},

    # Personnel Action (PAR) (10)
    {"cat": "Personnel Action (PAR)", "desc": "PAR for name change attachment upload fails in {system}. Error: {error}.", "res": "1. Verify attachment is PDF under 5MB. 2. Check for special characters.", "sop": "sop/par-attachment-fix"},
    {"cat": "Personnel Action (PAR)", "desc": "PAR routed to wrong S1 pool at {base} within {system}.", "res": "1. Instruct user to withdraw PAR and resubmit with correct routing.", "sop": "sop/par-wrong-routing"},
    {"cat": "Personnel Action (PAR)", "desc": "Award recommendation PAR stuck in draft in {system}. {symptom}.", "res": "1. Delete draft and start over. 2. Ensure all mandatory fields are filled.", "sop": "sop/award-par-draft"},
    {"cat": "Personnel Action (PAR)", "desc": "Promotion PAR generated incorrectly for wrong zone in {system}.", "res": "1. Verify TIG/TIS calculations. 2. S1 must manually correct zone.", "sop": "sop/promotion-par-zone"},
    {"cat": "Personnel Action (PAR)", "desc": "Lateral transfer PAR failing to push user to new UIC in {system}.", "res": "1. Check gaining unit's slot availability. 2. Force sync UIC hierarchy.", "sop": "sop/lateral-transfer-sync"},
    {"cat": "Personnel Action (PAR)", "desc": "Cannot add secondary reviewer to PAR routing chain in {system} using {browser}.", "res": "1. Use exact EmplID to search for reviewer. 2. Clear {browser} cache.", "sop": "sop/par-reviewer-add"},
    {"cat": "Personnel Action (PAR)", "desc": "MOS reclassification PAR approved but {system} profile not updating.", "res": "1. Check integration with ATRRS. 2. Escalate to Tier 2 database team.", "sop": "sop/mos-reclass-sync"},
    {"cat": "Personnel Action (PAR)", "desc": "Correction to military records PAR missing link to {system}.", "res": "1. Manually input iPERMS document ID. 2. Re-verify document.", "sop": "sop/iperms-link-par"},
    {"cat": "Personnel Action (PAR)", "desc": "Evaluation report PAR throwing validation error {error} in {system}.", "res": "1. Ensure rated dates do not overlap. 2. Check rater UIC.", "sop": "sop/eval-par-validation"},
    {"cat": "Personnel Action (PAR)", "desc": "Deployment (TCS) PAR not generating itinerary in {system}.", "res": "1. Verify mode of travel is selected. 2. Route to mobility officer.", "sop": "sop/tcs-itinerary-fix"},

    # Talent Profile & Other (10)
    {"cat": "Talent Profile", "desc": "Promotion points missing from {system} Talent Profile.", "res": "1. Verify weapons/ACFT synced from DTMS. 2. Submit helpdesk ticket for sync.", "sop": "sop/stp-dtms-sync"},
    {"cat": "Talent Profile", "desc": "Civilian education not showing in {system} after {days} days of submitting transcripts.", "res": "1. Verify HR Pro processed update. 2. Allow 48 hours for cache refresh.", "sop": "sop/civ-ed-update"},
    {"cat": "Talent Profile", "desc": "Language proficiency scores expired incorrectly in {system}. {symptom}.", "res": "1. Verify DLPT test date. 2. S1 must override expiration date.", "sop": "sop/language-score-fix"},
    {"cat": "Talent Profile", "desc": "ASVAB/GT score reflecting legacy data in {system} instead of re-test.", "res": "1. Force sync with testing center database. 2. Upload re-test slip.", "sop": "sop/gt-score-sync"},
    {"cat": "Roles/Permissions", "desc": "Commander unable to view unit roster at {base} in {system}. 'No Data Found'.", "res": "1. Verify Commander role provisioned to correct UIC. 2. Escalate to Security.", "sop": "sop/commander-roster-fix"},
    {"cat": "Roles/Permissions", "desc": "Read-only access not working for auditor in {system}. Error: {error}.", "res": "1. Re-apply auditor template. 2. Clear session cache.", "sop": "sop/auditor-access"},
    {"cat": "Onboarding", "desc": "New accession profile not appearing in {system} after {days} days.", "res": "1. Verify data pushed from recruiting. 2. Search by SSN in backend.", "sop": "sop/new-accession-search"},
    {"cat": "Onboarding", "desc": "Direct commission officer missing initial rank data in {system}.", "res": "1. Enter initial rank manually via accession PAR. 2. Attach oath of office.", "sop": "sop/direct-commission-rank"},
    {"cat": "Separation", "desc": "Retirement PAR approved but separation orders not generating in {system}.", "res": "1. Check generation batch job status. 2. Escalate to Transitions.", "sop": "sop/separation-orders-stuck"},
    {"cat": "Separation", "desc": "DD-214 worksheet locked in {system}. Cannot make final edits. {symptom}.", "res": "1. Unlock worksheet in transition module. 2. Re-route to soldier for signature.", "sop": "sop/dd214-unlock"}
]

# ==========================================
# 2. OFFICIAL PLAYBOOKS / JOB AIDS (100 RECORDS)
# ==========================================

MODULES = ["Transitions", "Absence", "Talent Management", "Pay & Benefits", "Onboarding", "Assignments", "Self-Service", "Workflow", "Promotions", "Evaluations", "Medical/Profiles", "Disciplinary", "Retention", "Retirement", "Deployments/TCS"]
FORMS = ["DD Form 214", "DA Form 31", "DD Form 1561", "DA Form 4187", "DD Form 2058", "DA Form 4856", "DD Form 93", "DA Form 638", "DA Form 1059", "DA Form 3349", "DD Form 4", "NGB Form 22"]
ROLES = ["HR Professional", "Commander", "S1 Pool", "Unit Admin", "Member", "Security Admin", "Approval Authority", "Rater", "Senior Rater", "Transitions Clerk"]

PLAYBOOK_TEMPLATES = [
    {"title": "{form} Processing in {system}", "content": "To process a {form} in {system}, navigate to the {module} module. Ensure all prerequisites are met. The {role} must verify the documentation before routing to the approval chain. If the worksheet is locked, revoke the signature, unlock the form, make the necessary edits, and route it back."},
    {"title": "{system} Data Sync and Correction", "content": "If a member's record in {system} is incorrect due to a legacy system sync issue, the {role} must submit an Admin Correction PAR. Attach the legacy records or manual calculations as supporting documentation. Allow 48 to 72 hours for the integration batch job to run."},
    {"title": "Troubleshooting {form} Approvals in {system}", "content": "If a {form} is stuck in 'Pending Approval' in {system} despite verbal approval, check the Approval Routing History. If the {role} node is skipped or stuck in a system loop, escalate the ticket to Tier 2. Do not attempt to manually force the workflow step."},
    {"title": "Role Provisioning for {role} in {system}", "content": "When granting elevated access to a {role} within {system}, ensure the subcategories map correctly to the UIC hierarchy. Have the user clear their browser cache before attempting their first login. Escalate to Tier 2 if 'Unauthorized' persists."},
    {"title": "Submitting {form} for Off-Cycle Processing in {system}", "content": "Off-cycle processing for {form} requires an override in {system}. The {role} must initiate an Exception to Policy (ETP) request. Once the ETP is digitally signed, attach it as a PDF and bypass the standard validation checks."},
    {"title": "{system} Audit Log Review", "content": "To investigate unauthorized changes within {system}, the {role} should pull the Transaction History Report. Filter the report by EmplID and date range. Any changes made outside of authorized IP ranges will be flagged for review."},
    {"title": "Resolving {form} Validation Errors in {system}", "content": "When a {form} throws a hard stop validation error in {system}, the {role} must ensure all mandatory fields (marked with an asterisk) are populated. Specifically, check that effective dates do not precede the member's entry date."},
    {"title": "Mass Approval Capabilities for {role} in {system}", "content": "The {role} can utilize the Mass Actions dashboard within {system} to approve multiple records simultaneously. This is only authorized for routine updates. Ensure no {form} attachments are missing before clicking 'Approve All'."},
    {"title": "Delegation of Authority in {system}", "content": "If the primary {role} is on leave, they must set up a delegation proxy in {system}. The proxy will receive all {form} routing notifications. Note: Delegation does not transfer sub-permissions, only routing visibility."},
    {"title": "Reversing a Finalized {form} in {system}", "content": "Once a {form} reaches 'Applied' status in {system}, it cannot be deleted. The {role} must submit a Revocation PAR to nullify the transaction. The revocation will reverse the financial or personnel impacts on the next system cycle."},
    {"title": "{system} Interface with iPERMS", "content": "Documents generated via {form} in {system} are designed to automatically push to iPERMS. If the batch push fails, the {role} must download the generated PDF and manually upload it via the Web Upload portal."},
    {"title": "Handling {form} Attachment Size Limits in {system}", "content": "When attaching supporting documents to a {form} in {system}, ensure the total file size does not exceed 5MB. If the file is too large, the {role} must compress the PDF or split it into multiple parts and name them sequentially."},
    {"title": "{system} Dependency on DTMS Data", "content": "{system} heavily relies on data pushed from DTMS. If training data required for {form} is missing, the {role} cannot manually override it in IPPS-A. The soldier must have the training room update DTMS, and wait 48 hours for the sync."},
    {"title": "Routing {form} Across Major Commands in {system}", "content": "If a {form} needs to route to a {role} in a different Major Command within {system}, standard UIC routing will fail. You must use the 'Search by EmplID' function to explicitly add the external approver to the workflow chain."},
    {"title": "Emergency Escalation for {system}", "content": "In the event of a critical system failure preventing the processing of {form} in {system}, the {role} should initiate the downtime manual procedure. Submit a priority ticket to the AESD and process the action via paper copy until the system is restored."},
    {"title": "Updating Duty Status via {form} in {system}", "content": "Processing a {form} will automatically change the member's duty status in {system}. The {role} must verify the effective date to prevent accidental AWOL status generation or erroneous pay deductions."},
    {"title": "Reassigning Stuck {form} Workflows in {system}", "content": "If a {role} separates or PCSs while a {form} is in their queue, the item will become orphaned in {system}. The S1 Pool administrator must use the 'Reassign Work' tool to pull the item back and route it to an active user."},
    {"title": "Generating {module} Strength Reports in {system}", "content": "To generate accurate strength rosters, the {role} should run the Pre-Defined Query (PDQ) for {module} in {system}. Ensure that any pending {form} actions are factored into your offline calculations, as the PDQ only pulls 'Applied' statuses."},
    {"title": "Correcting {form} Effective Dates in {system}", "content": "The effective date on a {form} drives all downstream calculations in {system}. If the {role} enters a future date by mistake, the transaction will sit in a 'Suspended' state until that date is reached."},
    {"title": "Restricted View Access for {form} in {system}", "content": "Due to PII/PHI regulations, access to view a completed {form} in {system} is strictly limited. Only the member and the designated {role} with the 'Privacy' sub-role can open the document attachments."}
]

# ==========================================
# 3. GENERATION FUNCTIONS
# ==========================================

def get_absolute_data_dir():
    """Dynamically resolves the root /data directory regardless of where script is run."""
    script_dir = os.path.dirname(os.path.abspath(__file__))
    project_root = os.path.abspath(os.path.join(script_dir, "../../../"))
    data_dir = os.path.join(project_root, "data")
    os.makedirs(data_dir, exist_ok=True)
    return data_dir

def generate_tickets(count=1000, data_dir=""):
    tickets = []
    for i in range(count):
        template = random.choice(PROBLEM_TEMPLATES)
        
        # Deep dynamic formatting
        desc = template["desc"].format(
            symptom=random.choice(SYMPTOMS),
            error=random.choice(ERRORS),
            days=random.choice(DAYS),
            browser=random.choice(BROWSERS),
            base=random.choice(BASES),
            system=random.choice(SYSTEMS)
        )
        
        ticket = {
            "ticket_id": f"INC-10{i:04d}",
            "category": template["cat"],
            "problem_description": desc,
            "resolution_steps": template["res"],
            "sop_link": f"https://kb.internal.mil/{template['sop']}"
        }
        tickets.append(ticket)
    
    file_path = os.path.join(data_dir, "kb_tickets.json")
    with open(file_path, "w") as f:
        json.dump(tickets, f, indent=4)
    print(f"✅ Generated {count} synthetic historical tickets at {file_path}")

def generate_playbooks(count=100, data_dir=""):
    playbooks = []
    generated_titles = set()
    
    attempts = 0
    while len(playbooks) < count and attempts < 10000:
        attempts += 1
        template = random.choice(PLAYBOOK_TEMPLATES)
        form = random.choice(FORMS)
        module = random.choice(MODULES)
        role = random.choice(ROLES)
        system = random.choice(SYSTEMS)
        
        title = template["title"].format(form=form, module=module, role=role, system=system)
        
        # Ensure we only generate strictly unique Playbooks
        if title not in generated_titles:
            generated_titles.add(title)
            content = template["content"].format(form=form, module=module, role=role, system=system)
            
            # Create a clean URL slug
            slug = title.lower().replace(" ", "-").replace("/", "-").replace("&", "and")
            
            playbook = {
                "title": title,
                "content": content,
                "link": f"https://ipps-a.army.mil/job-aids/{slug}"
            }
            playbooks.append(playbook)

    file_path = os.path.join(data_dir, "playbooks.json")
    with open(file_path, "w") as f:
        json.dump(playbooks, f, indent=4)
    print(f"✅ Generated {len(playbooks)} highly unique official Job Aids at {file_path}")

if __name__ == "__main__":
    data_directory = get_absolute_data_dir()
    generate_tickets(count=1000, data_dir=data_directory)
    generate_playbooks(count=100, data_dir=data_directory)