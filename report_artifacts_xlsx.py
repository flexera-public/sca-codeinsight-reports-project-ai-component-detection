'''
Copyright 2026 Flexera Software LLC
See LICENSE.TXT for full license text
SPDX-License-Identifier: MIT

File : report_artifacts_xlsx.py
'''

import logging
import xlsxwriter

import _version
import usage_text
import common.branding.xlsx.xlsx_formatting as formatting

logger = logging.getLogger(__name__)

#------------------------------------------------------------------#
def generate_xlsx_report(reportData):
    logger.info("    Entering generate_xlsx_report")

    reportName = reportData["reportName"]
    projectName = reportData["topLevelProjectName"]
    reportFileNameBase = reportData["reportFileNameBase"]
    reportTimeStamp = reportData["reportTimeStamp"]
    inventoryData = reportData["inventoryData"]
    searchTermViolations = reportData["searchTermViolations"]
    projectHierarchy = reportData["projectHierarchy"]
    reportOptions = reportData["reportOptions"]
    showProjectColumn = len(reportData["projectList"]) > 1
    includeVulnerabilities = reportOptions["includeVulnerabilities"]

    xlsxFile = reportFileNameBase + ".xlsx"
    workbook = xlsxwriter.Workbook(xlsxFile)

    cellFormat = workbook.add_format(formatting.standardCellFormatProperties)
    cellLinkFormat = workbook.add_format(formatting.linkCellFormatProperties)
    tableHeaderFormat = workbook.add_format(formatting.tableHeaderFormatProperties)
    hierarchyCellFormat = workbook.add_format(formatting.hierarchyCellFormatProperties)
    approvedFormat = workbook.add_format(formatting.approvedCellFormat)
    rejectedFormat = workbook.add_format(formatting.rejectedCellFormat)

    aiYesFormat = dict(formatting.standardCellFormatProperties)
    aiYesFormat.update({"bg_color": formatting.rejectedColor, "font_color": formatting.white, "bold": True, "align": "center"})
    aiNoFormat = dict(formatting.standardCellFormatProperties)
    aiNoFormat.update({"bg_color": formatting.approvedColor, "font_color": formatting.white, "bold": True, "align": "center"})
    aiYesFormat = workbook.add_format(aiYesFormat)
    aiNoFormat = workbook.add_format(aiNoFormat)

    titleFormat = workbook.add_format({"font_size": 16, "bold": True, "font_color": formatting.reveneraGreen,
                                       "bg_color": formatting.reveneraGray, "valign": "vcenter", "indent": 1})

    ###############################################################################################
    # Summary
    summaryWorksheet = workbook.add_worksheet('Summary')
    summaryWorksheet.set_tab_color(formatting.reveneraGreen)
    summaryWorksheet.hide_gridlines(2)
    summaryWorksheet.set_column(0, 0, 30)
    summaryWorksheet.set_column(1, 1, 50)
    summaryWorksheet.set_row(0, 30)
    summaryWorksheet.merge_range(0, 0, 0, 1, reportName.upper(), titleFormat)
    summaryDetails = [
        ("Report", reportName),
        ("Project", projectName),
        ("Publisher", "Revenera Code Insight"),
        ("Report Generated", reportTimeStamp),
        ("Report Version", _version.__version__),
        ("Total Components", reportData["totalComponents"]),
        ("AI Components Detected", reportData["aiComponentCount"]),
        ("AI Search Term Violations", reportData["violationCount"]),
    ]
    boldFormat = workbook.add_format(formatting.boldCellFormatProperties)
    for row, (label, value) in enumerate(summaryDetails, start=1):
        summaryWorksheet.write(row, 0, label, boldFormat)
        summaryWorksheet.write(row, 1, value, cellFormat)

    ###############################################################################################
    # Project hierarchy
    if showProjectColumn:
        hierarchyWorksheet = workbook.add_worksheet('Project Hierarchy')
        hierarchyWorksheet.hide_gridlines(2)
        hierarchyWorksheet.write(0, 1, projectName, hierarchyCellFormat)
        display_project_hierarchy(hierarchyWorksheet, projectHierarchy, 0, 1, hierarchyCellFormat)

    ###############################################################################################
    # Components
    componentsWorksheet = workbook.add_worksheet('Components')
    componentsWorksheet.hide_gridlines(2)

    tableHeaders = []
    columnWidths = []
    if showProjectColumn:
        tableHeaders.append("PROJECT NAME")
        columnWidths.append(25)
    tableHeaders += ["COMPONENT", "VERSION", "LICENSE", "APPROVAL STATUS", "AI MODEL", "USAGE GUIDANCE"]
    columnWidths += [40, 15, 25, 15, 12, 50]
    if includeVulnerabilities:
        tableHeaders.append("VULNERABILITIES")
        columnWidths.append(18)

    for column, width in enumerate(columnWidths):
        componentsWorksheet.set_column(column, column, width)
    componentsWorksheet.write_row(0, 0, tableHeaders, tableHeaderFormat)

    row = 0
    for inventoryID, item in inventoryData.items():
        row += 1
        logger.debug("        Reporting for inventory item %s" %inventoryID)
        column = 0

        if showProjectColumn:
            componentsWorksheet.write(row, column, item["projectName"], cellFormat)
            column += 1

        write_link_or_text(componentsWorksheet, row, column, item["componentUrl"], item["componentName"], cellFormat, cellLinkFormat)
        column += 1

        componentsWorksheet.write(row, column, item["componentVersionName"], cellFormat)
        column += 1

        write_link_or_text(componentsWorksheet, row, column, item["selectedLicenseUrl"], item["selectedLicenseName"], cellFormat, cellLinkFormat)
        column += 1

        statusFormat = {"Approved": approvedFormat, "Rejected": rejectedFormat}.get(item["approvalStatus"], cellFormat)
        componentsWorksheet.write(row, column, item["approvalStatus"], statusFormat)
        column += 1

        if item["isAIModel"]:
            componentsWorksheet.write(row, column, "TRUE", aiYesFormat)
        else:
            componentsWorksheet.write(row, column, "FALSE", aiNoFormat)
        column += 1

        componentsWorksheet.write(row, column, usage_text.to_plain_text(item["usageText"]), cellFormat)
        column += 1

        if includeVulnerabilities:
            componentsWorksheet.write(row, column, "Yes" if item["hasVulnerabilities"] else "No", cellFormat)

    componentsWorksheet.autofilter(0, 0, max(row, 1), len(tableHeaders) - 1)
    componentsWorksheet.freeze_panes(1, 0)

    ###############################################################################################
    # AI search term violations
    violationsWorksheet = workbook.add_worksheet('AI Search Term Violations')
    violationsWorksheet.hide_gridlines(2)

    violationHeaders = ["#"]
    violationWidths = [6]
    if showProjectColumn:
        violationHeaders.append("PROJECT NAME")
        violationWidths.append(25)
    violationHeaders += ["SEARCH TERM", "FILE PATH"]
    violationWidths += [25, 100]

    for column, width in enumerate(violationWidths):
        violationsWorksheet.set_column(column, column, width)
    violationsWorksheet.write_row(0, 0, violationHeaders, tableHeaderFormat)

    row = 0
    for index, violation in enumerate(searchTermViolations, start=1):
        row += 1
        column = 0
        violationsWorksheet.write(row, column, index, cellFormat)
        column += 1
        if showProjectColumn:
            violationsWorksheet.write(row, column, violation["projectName"], cellFormat)
            column += 1
        violationsWorksheet.write(row, column, violation["searchTerm"], cellFormat)
        column += 1
        violationsWorksheet.write(row, column, violation["filePath"], cellFormat)

    violationsWorksheet.autofilter(0, 0, max(row, 1), len(violationHeaders) - 1)
    violationsWorksheet.freeze_panes(1, 0)

    workbook.close()

    logger.info("    Exiting generate_xlsx_report")
    return xlsxFile


#------------------------------------------------------------#
def write_link_or_text(worksheet, row, column, url, text, cellFormat, cellLinkFormat):
    if url and url.lower().startswith(("http://", "https://")):
        worksheet.write_url(row, column, url, cellLinkFormat, string=text)
    else:
        worksheet.write(row, column, text, cellFormat)


#------------------------------------------------------------#
def display_project_hierarchy(worksheet, parentProject, row, column, boldCellFormat):
    column += 1  # We are a level down so we need to indent
    row += 1

    for childProject in sorted(parentProject["childProject"], key=lambda item: item.get("name")):
        worksheet.write(row, column, childProject["name"], boldCellFormat)
        row = display_project_hierarchy(worksheet, childProject, row, column, boldCellFormat)
    return row
