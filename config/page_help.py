"""Short, optional task guidance keyed by Django route name."""

GUIDES = {
    "presentation-snapshot": (
        "Save the starting point for your presentation.",
        "Before practice, download a snapshot. Before the presentation, choose that file, review its date and case count, then confirm the restore.",
        "Use a file from this installation. Sign back in with credentials that were valid when you saved it.",
    ),
    "presentation-setup": (
        "Prepare the local or hosted demonstration dataset.",
        "Keep this page open while stations are populated. Reopen it and continue after an interruption. Open Presentation snapshot to save the prepared database or restore it before rehearsal.",
        "The generator preserves existing records and passwords. Use Account management to issue an individual temporary password.",
    ),
    "case-packaging": (
        "Case packaging",
        "Review this case’s goods, evidence and package history. Select an eligible inventory line and enter the quantity physically packed.",
        "Print the label and use the package record to issue a seal and dispatch to the receiving warehouse.",
    ),
    "custody": (
        "Track packages, seals, dispatches, warehouse receipts, discrepancies, storage and expiry checks.",
        "Look up a package by typed ID or create a package from a seized inventory line with stock remaining.",
        "Unresolved receipt differences stay outside available warehouse stock until reviewed by HQ.",
    ),
    "custody-package": (
        "Manage labels, seals, handovers, storage location and expiry checks for one package.",
        "Print the QR and barcode label, record active seals before dispatch, and log bay/rack movements after receipt.",
        "An expiry alert never permits sale or disposal without separate authorization.",
    ),
    "custody-discrepancy": (
        "Compare sent and received counts and record HQ follow-up.",
        "Assign follow-up or upload reinspection evidence before resolving the difference.",
        "Both original sender and receiver counts and acknowledgements are preserved.",
    ),
    "command": (
        "Review station activity and outstanding Control Room work.",
        "Use the Collector and Control Room views to move between station totals and exceptions. Filter by period, station, shift, case type and goods category.",
        "A schematic marker shows reported activity, not checkpoint effectiveness. Confirm case and shift source records before escalating.",
    ),
    "cases": (
        "Review case intake within your assignment.",
        "Search by numeric case ID, station or serial. Open the case ID to see its files.",
        "A draft does not count toward shift reconciliation.",
    ),
    "case-new": (
        "Register one detention or direct seizure.",
        "Enter event details, then save to add people, inventory and evidence.",
        "Use training records only. Preserve the original paper serial and signed copy.",
    ),
    "case-detail": (
        "Review the operation and check missing steps.",
        "Use the case sections to add details and preserve original documents.",
        "Submit from Overview after checking all entries. Submission locks the particulars.",
    ),
    "case-tab": (
        "Work on a single case.",
        "Save each entry before changing sections. Use Evidence for originals, then Service and consent for outcomes.",
        "Use Papers to prepare a copy for signature. Record proof of service separately.",
    ),
    "case-reconcile": (
        "Compare station reports with case intake.",
        "Choose the date the shift started and open Included cases.",
        "Check late entries and scope before investigating differences. Missing reports are not zero.",
    ),
    "shifts": (
        "Check expected reports for each station and shift.",
        "Choose start dates and filters, then select Search. Open a station to file or inspect a report.",
        "Confirmed zero counts as submitted. Refresh to see new reports. Times use Pakistan time.",
    ),
    "shift-calendar": (
        "Publish duties for selected stations.",
        "Choose a preset or enter times and dates. Earlier end times fall on the next day.",
        "Publishing fixes the reporting list and guidance version. Check all selections first.",
    ),
    "shift-detail": (
        "Review the station handover and its history.",
        "Read the guidance and check duty officers and counts. Authorized officers can file once the shift ends.",
        "Corrections need a reason and independent review. Keep personal information out of review notes.",
    ),
    "shift-rules": (
        "Keep versions of the instructions used for reporting.",
        "Record the source and steps. Leave both thresholds blank if no target is available.",
        "New schedules can use this version. Earlier shifts retain their original guidance.",
    ),
    "shift-alerts": (
        "Track reports awaiting follow-up.",
        "Open a station to see its assignment. Assigned officers acknowledge and resolve after filing.",
        "Refresh to recalculate reminders. An escalation is visible in this portal only.",
    ),
    "login": (
        "Sign in with the account issued to you.",
        "Enter your username and password. Use the eye button to check what you typed.",
        "If you received a temporary password, choose a new one when prompted. Ask your administrator if you cannot sign in.",
    ),
    "home": (
        "This is your starting point after sign-in.",
        "Check your office and roles, then choose a task from the sidebar or open the menu on a small screen.",
        "Only available sections appear. If an assignment is missing, ask your administrator to check your posting and access.",
    ),
    "profile": (
        "Keep your own contact details up to date.",
        "Check the username, edit your name or email and select Save changes.",
        "Use Change password for sign-in security. Your posting and permissions are managed separately.",
    ),
    "password": (
        "Choose a new password for this account.",
        "Enter your current or temporary password in Old password. Type the new one twice.",
        "Select Change password. You stay signed in here and must sign in again on other devices.",
    ),
    "directory": (
        "Manage who can sign in to the system.",
        "Search by name or username and select an account. Use Create account for a new login.",
        "A login lets someone sign in. Their personnel record holds their posting and duties.",
    ),
    "directory-read": (
        "Check whether an officer has an active login.",
        "Enter part of a name or username, choose a status and select Search.",
        "Select Clear to see the full list again. Ask an administrator to correct account details.",
    ),
    "create": (
        "Give one person an individual login.",
        "Choose a unique username, fill in the details and enter a temporary password twice.",
        "Select Create account, share the password privately, then use Assign access to choose roles.",
    ),
    "detail": (
        "Manage the selected officer’s login.",
        "Choose a unique username. Changing it keeps the same password. Use Assign access for roles or Reset password for a lost password.",
        "Deactivation blocks sign-in and ends access on other devices. The account record is retained.",
    ),
    "reset": (
        "Help an officer regain access when they forget their password.",
        "Check the username and enter the same temporary password in both fields.",
        "Select Reset password and share it privately. The officer must replace it at the next sign-in.",
    ),
    "roles": (
        "A role is a set of permissions you can give to several people.",
        "Name the role, select only the actions needed and choose Save role.",
        "Open Account management, select an officer, then choose Assign access to give them the role.",
    ),
    "role": (
        "Change what everyone with this role can do.",
        "Review the selected permissions. Tick to grant or clear to remove one, then select Save role.",
        "To change access for just one person, use Assign access on their account instead.",
    ),
    "assignment": (
        "Choose which roles this account holds.",
        "Check the username, select the required roles and choose Save access.",
        "Permissions from all selected roles apply together. The office label alone does not grant access.",
    ),
    "activity": (
        "Find out who performed an action and when.",
        "Search by action or username and choose a time order. Select Search, then open Change details where available.",
        "Denied means the action was blocked. This history is read-only.",
    ),
    "network": (
        "Find headquarters, branches, stations and storage facilities.",
        "Search by name or ID, choose a type or change the sort order. Select a unit name to see its reporting line and team.",
        "Use the FBR listings to check published names. Only operational units have teams and assignments.",
    ),
    "unit": (
        "Check where this unit reports and who works here.",
        "Review the parent office and region. Open a reporting unit to go down one level.",
        "Under Assigned personnel, select an officer to see their current duty.",
    ),
    "unit-create": (
        "Add an office, station or facility to the organization.",
        "Choose a unique code and the correct type. Select the office it reports to unless this is headquarters.",
        "Check the code and type before saving. Both stay fixed. Add personnel through their individual postings.",
    ),
    "unit-edit": (
        "Correct a unit’s name, contact details or reporting line.",
        "The parent is the office this unit reports to. Check the reporting line before selecting Save record.",
        "Moving a unit can change which regional supervisors can see it.",
    ),
    "roster": (
        "Find people and check their current duties.",
        "Search for a name or employee ID. Select the person to see their posting.",
        "A person can be on the roster without a login.",
    ),
    "person": (
        "Check this officer’s current unit and duty.",
        "Match the employee ID and designation before relying on the posting.",
        "If the information is incorrect, ask the person responsible for postings to review it.",
    ),
    "person-create": (
        "Add a person to the operational roster.",
        "Enter the employee ID, name and designation. Link an existing account only if it belongs to this person.",
        "Select Save record, then choose a unit and duty to assign the first posting.",
    ),
    "person-edit": (
        "Correct an officer’s details or link their login.",
        "Match the employee ID to the selected account before saving. Leave Account blank if no login is needed.",
        "To transfer the officer, return to their record and change the posting.",
    ),
    "roster-import": (
        "Add several people from one spreadsheet.",
        "Download the template, keep the headings and fill in each active office code. Save as UTF-8 CSV and select Preview import.",
        "Correct flagged rows and upload again. Confirm import saves new people and skips unchanged records.",
    ),
    "references": (
        "Check information from published FBR documents before relying on it.",
        "Stage the list if prompted. Search by entry name or key, or choose Needs clarification and apply the filters. Open a source title to check the original wording.",
        "Retain as reference keeps a citation. Flag for review marks uncertainty. Neither action opens or closes a station.",
    ),
    "revisions": (
        "Review a proposed name change for an office.",
        "Choose a unit, enter its proposed name and explain why. Select Submit proposal for another manager to review.",
        "Approval updates the name. Roll back restores the previous name if no later change is in the way.",
    ),
    "lookups": (
        "Maintain standard choices for goods, measurement units and documents.",
        "For example, choose Measurement unit, enter KG as the code and Kilogram as the label, then select Save entry.",
        "Select a saved label to edit it. Clear Active to retire a choice while keeping its record.",
    ),
    "lookup": (
        "Update an existing choice without changing its code.",
        "Correct the label or clear Active to retire it, then select Save entry.",
        "To use a different code, return to Lookup lists and add a separate entry.",
    ),
    "tariff": (
        "Look up historical Pakistan Customs Tariff (PCT) classifications.",
        "Search by the first digits of a code. For imports, download the CSV template and keep the code column as text so leading zeros remain.",
        "Use the listed source and edition. Conflicting rows block the import and leave existing codes unchanged.",
    ),
}

MANAGER_STEPS = {
    "network": "Use Add unit for a new location. Create its parent office first.",
    "unit": "To add someone, open Personnel, select their record and assign them to this unit.",
    "roster": "Choose Add officer for one person or Import CSV for a group.",
    "person": "Choose a unit and duty to assign or transfer the officer. End posting removes the current assignment and keeps its history.",
}


def page_help(request):
    match = request.resolver_match
    if not match or match.namespace:
        return {}
    name = match.url_name
    if name == "admin-password":
        name = "password"
    access = getattr(request, "access", None)
    if name == "directory" and access and not access.technical:
        name = "directory-read"
    guide = GUIDES.get(name)
    if guide and name in MANAGER_STEPS and access and access.manage_units:
        guide = (*guide[:2], MANAGER_STEPS[name])
    return {"page_guide": guide}
