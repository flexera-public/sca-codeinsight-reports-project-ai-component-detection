'''
Copyright 2026 Flexera Software LLC
See LICENSE.TXT for full license text
SPDX-License-Identifier: MIT

File : report_data.py
'''
import logging
from collections import OrderedDict

import report_data_db

logger = logging.getLogger(__name__)

# Search terms that indicate AI usage within scanned files. Any match of one of these terms
# is reported as an AI Search Term Violation. Matching is case insensitive.
AI_SEARCH_TERMS = [
    "MODEL_PATH",
    "model=",
    "pipeline",
    "tokenizer.encode(",
    "from_pretrained",
    "from transformers",
    "from openai",
    "pip install vllm",
    "vllm serve",
    "docker model",
    "sglang",
    "OPENAI_BASE_URL",
    "OPENAI_API_KEY",
]

APPROVAL_STATUS = {
    "4": "Not Reviewed",
    "6": "Approved",
    "7": "Rejected",
}


#-------------------------------------------------------------------#
def gather_data_for_report(projectID, reportData):
    logger.info("Entering gather_data_for_report")

    reportOptions = reportData["reportOptions"]
    includeChildProjects = reportOptions["includeChildProjects"]  # True/False

    topLevelProjectName = report_data_db.get_projects_data(projectID)
    if topLevelProjectName is None:
        topLevelProjectName = "Project %s" % projectID

    if includeChildProjects:
        projectList = report_data_db.get_child_projects(projectID)
        projectHierarchy = report_data_db.get_project_hierarchy(projectID)
    else:
        projectList = [projectID]
        projectHierarchy = {'id': projectID, 'name': topLevelProjectName, 'childProject': []}

    inventoryData = {}
    searchTermViolations = []
    aiTerms = {term.lower(): term for term in AI_SEARCH_TERMS}

    for currentProjectID in projectList:

        projectName = report_data_db.get_projects_data(currentProjectID) or ("Project %s" % currentProjectID)

        #####################################################
        # Inventory
        inventoryItems = report_data_db.get_inventory_data(currentProjectID)
        inventoryItemsCustom = report_data_db.get_inventory_data_custom(currentProjectID)

        # Items using a custom component version take precedence
        inventoryByID = {}
        for item in (inventoryItems if isinstance(inventoryItems, list) else []):
            inventoryByID[item["inventoryId"]] = item
        for item in (inventoryItemsCustom if isinstance(inventoryItemsCustom, list) else []):
            inventoryByID[item["inventoryId"]] = item

        if not inventoryByID:
            logger.warning("    Project %s contains no inventory items" % projectName)
            print("Project %s contains no inventory items." % projectName)

        for inventoryID, inventoryItem in inventoryByID.items():
            inventoryData[inventoryID] = {
                "projectName": projectName,
                "componentName": inventoryItem.get("componentName") or "",
                "componentVersionName": inventoryItem.get("componentVersionName") or "",
                "componentUrl": inventoryItem.get("componentUrl") or "",
                "selectedLicenseName": determine_license_name(inventoryItem),
                "selectedLicenseUrl": inventoryItem.get("licenseUrl") or "",
                "approvalStatus": APPROVAL_STATUS.get(str(inventoryItem.get("approvalStatus")), "Unknown"),
                "isAIModel": is_true(inventoryItem.get("AIModel")),
                "usageText": inventoryItem.get("usageText") or "",
                "hasVulnerabilities": inventoryItem.get("hasVulnerabilities") == "Yes",
            }

        #####################################################
        # AI search term matches within the scanned files
        searchTermMatches = report_data_db.get_search_term_matches(currentProjectID)
        for match in (searchTermMatches if isinstance(searchTermMatches, list) else []):
            searchTerm = (match.get("searchTerm") or "").strip()
            if searchTerm.lower() in aiTerms:
                searchTermViolations.append({
                    "projectName": projectName,
                    "searchTerm": searchTerm,
                    "filePath": match.get("filePath") or "",
                })

    sortedInventoryData = OrderedDict(sorted(
        inventoryData.items(),
        key=lambda x: (x[1]["componentName"].lower(), x[1]["componentVersionName"].lower(), x[1]["selectedLicenseName"].lower())))

    searchTermViolations.sort(key=lambda v: (v["projectName"].lower(), v["filePath"].lower(), v["searchTerm"].lower()))

    reportData["topLevelProjectName"] = topLevelProjectName
    reportData["projectList"] = projectList
    reportData["projectHierarchy"] = projectHierarchy
    reportData["inventoryData"] = sortedInventoryData
    reportData["searchTermViolations"] = searchTermViolations
    reportData["totalComponents"] = len(sortedInventoryData)
    reportData["aiComponentCount"] = sum(1 for item in sortedInventoryData.values() if item["isAIModel"])
    reportData["violationCount"] = len(searchTermViolations)

    return reportData


#-------------------------------------------------------------------#
def is_true(value):
    '''The AI flag can be returned as a boolean, a number or a string depending on the database'''
    if isinstance(value, str):
        return value.strip().lower() in ("1", "true", "t", "yes", "y")
    return bool(value)


#-------------------------------------------------------------------#
def determine_license_name(inventoryItem):
    for key in ("spdxIdentifier", "spdxLicName"):
        value = inventoryItem.get(key)
        if value and value.strip():
            return value.strip()

    licenseName = (inventoryItem.get("selectedLicenseName") or "").strip()
    if licenseName == "I don't know":
        return ""
    return licenseName
