'''
Copyright 2026 Flexera Software LLC
See LICENSE.TXT for full license text
SPDX-License-Identifier: MIT

File : report_artifacts_html.py
'''
import base64
import logging
import os
from html import escape

import _version
import usage_text

logger = logging.getLogger(__name__)

BRANDING_DIRECTORY = os.path.join(os.path.dirname(os.path.realpath(__file__)), "common", "branding")

CSS = '''
        body { font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; margin: 0; background-color: #FFFFFF; color: #323E48; }
        .content { padding: 0 24px 24px 24px; }
        .header .logo img { height: 32px; display: block; }
        .report-title { float: left !important; padding-top: 16px; padding-bottom: 14px; }
        .project-info { margin-bottom: 18px; font-size: 14px; }
        .project-info p { margin: 4px 0; }
        .summary { background-color: #FFFFFF; padding: 10px 15px; border: 1px solid #D3D3D3; border-top: 4px solid #1ED65F; border-radius: 5px; margin-bottom: 20px; }
        .summary-item { display: inline-block; margin-right: 30px; padding: 10px; }
        .summary-label { font-weight: bold; color: #323E48; font-size: 12px; text-transform: uppercase; }
        .summary-value { font-size: 24px; color: #323E48; font-weight: bold; }
        .summary-value.alert { color: #C00000; }
        table { width: 100%; border-collapse: collapse; background-color: white; border: 1px solid #D3D3D3; }
        th { padding: 10px 12px; text-align: left; text-transform: uppercase; }
        td { padding: 10px 12px; border-bottom: 1px solid #D3D3D3; vertical-align: top; }
        tr:hover { background-color: #F2F2F2; }
        tr:last-child td { border-bottom: none; }
        .ai-model-true { background-color: #C00000; color: white; padding: 4px 8px; border-radius: 3px; font-weight: bold; font-size: 11px; }
        .ai-model-false { background-color: #008000; color: white; padding: 4px 8px; border-radius: 3px; font-weight: bold; font-size: 11px; }
        .license { font-family: 'Courier New', monospace; background-color: #EBEBEB; padding: 2px 6px; border-radius: 3px; font-size: 12px; }
        .usage-guidance { max-width: 300px; font-size: 12px; color: #323E48; }
        .component-link { color: #323E48; text-decoration: none; font-weight: bold; }
        .component-link:hover { text-decoration: underline; }
        .report-footer { height: auto; text-align: center; color: #323E48; }
        .report-footer p { margin: 4px 0; }
        .version-na { color: #808080; font-style: italic; }
        .status-approved { color: #008000; }
        .status-rejected { color: #C00000; }
        .status-notreviewed { color: #323E48; }

        .filter-container { background-color: #EBEBEB; padding: 12px 15px; border-radius: 5px; margin-bottom: 20px; display: flex; align-items: center; gap: 15px; }
        .filter-label { font-weight: 600; color: #323E48; font-size: 14px; }
        .toggle-switch { position: relative; display: inline-block; width: 60px; height: 30px; }
        .toggle-switch input { opacity: 0; width: 0; height: 0; }
        .slider { position: absolute; cursor: pointer; top: 0; left: 0; right: 0; bottom: 0; background-color: #808080; transition: .4s; border-radius: 30px; }
        .slider:before { position: absolute; content: ""; height: 22px; width: 22px; left: 4px; bottom: 4px; background-color: white; transition: .4s; border-radius: 50%; }
        input:checked + .slider { background-color: #1ED65F; }
        input:checked + .slider:before { transform: translateX(30px); }
        .filter-description { color: #323E48; font-size: 13px; }
        .filter-count { color: #323E48; font-weight: bold; }
        tr.hidden { display: none; }

        .table-toolbar { display: flex; align-items: center; flex-wrap: wrap; gap: 15px; margin: 15px 0 10px 0; }
        .table-toolbar input[type=search] { padding: 7px 10px; border: 1px solid #808080; border-radius: 4px; font-size: 13px; width: 260px; }
        .table-toolbar label { font-size: 13px; color: #323E48; }
        .table-toolbar select { padding: 5px; font-size: 13px; margin-left: 4px; }
        .table-info { font-size: 13px; color: #323E48; }
        .pager { display: flex; align-items: center; justify-content: flex-end; gap: 6px; margin: 10px 0; flex-wrap: wrap; }
        .pager button { padding: 5px 10px; border: 1px solid #808080; background-color: white; color: #323E48; border-radius: 3px; cursor: pointer; font-size: 12px; }
        .pager button:hover:not(:disabled) { background-color: #EBEBEB; }
        .pager button.active { background-color: #323E48; color: white; border-color: #323E48; }
        .pager button:disabled { opacity: 0.4; cursor: default; }
        .pager .ellipsis { color: #808080; padding: 0 2px; }

        .violations-section { margin-top: 30px; }
        .violations-section h2 { color: #323E48; font-size: 18px; margin-bottom: 10px; padding-bottom: 8px; border-bottom: 2px solid #1ED65F; }
        .violations-banner { background-color: #F9E6E6; border-left: 4px solid #C00000; padding: 12px 16px; border-radius: 0 4px 4px 0; margin-bottom: 15px; font-size: 14px; color: #C00000; font-weight: 600; }
        .violations-banner.clear { background-color: #E6F2E6; border-left-color: #008000; color: #008000; }
        .search-term-badge { background-color: #C00000; color: white; padding: 2px 8px; border-radius: 3px; font-family: 'Courier New', monospace; font-size: 12px; font-weight: bold; }
        .file-path-cell { font-family: 'Courier New', monospace; font-size: 12px; color: #323E48; word-break: break-all; }
'''
SCRIPT = '''
        const PAGE_WINDOW = 2;
        const tableControllers = {};

        // Filters rows by a text query on a data attribute, then paginates the matches
        function createTableController(cfg) {
            const table = document.getElementById(cfg.tableId);
            if (!table) { return null; }
            const search = document.getElementById(cfg.searchId);
            const sizeSelect = document.getElementById(cfg.sizeId);
            const info = document.getElementById(cfg.infoId);
            const pager = document.getElementById(cfg.pagerId);
            const rows = Array.from(table.querySelectorAll('tbody tr'));
            const state = { page: 1 };

            function pageButton(label, page, disabled, active) {
                const button = document.createElement('button');
                button.type = 'button';
                button.textContent = label;
                button.disabled = disabled;
                if (active) { button.className = 'active'; }
                button.addEventListener('click', function () { state.page = page; refresh(); });
                return button;
            }

            function renderPager(totalPages) {
                pager.innerHTML = '';
                if (totalPages <= 1) { return; }
                pager.appendChild(pageButton('Prev', state.page - 1, state.page === 1, false));
                let last = 0;
                for (let p = 1; p <= totalPages; p++) {
                    if (p === 1 || p === totalPages || Math.abs(p - state.page) <= PAGE_WINDOW) {
                        if (p - last > 1) {
                            const gap = document.createElement('span');
                            gap.className = 'ellipsis';
                            gap.textContent = '...';
                            pager.appendChild(gap);
                        }
                        pager.appendChild(pageButton(String(p), p, false, p === state.page));
                        last = p;
                    }
                }
                pager.appendChild(pageButton('Next', state.page + 1, state.page === totalPages, false));
            }

            function refresh() {
                const query = search ? search.value.trim().toLowerCase() : '';
                const matches = rows.filter(function (row) {
                    if (cfg.extraFilter && !cfg.extraFilter(row)) { return false; }
                    return !query || (row.getAttribute(cfg.attr) || '').indexOf(query) !== -1;
                });

                const pageSize = sizeSelect.value === 'all' ? Math.max(matches.length, 1) : parseInt(sizeSelect.value, 10);
                const totalPages = Math.max(Math.ceil(matches.length / pageSize), 1);
                state.page = Math.min(Math.max(state.page, 1), totalPages);
                const first = (state.page - 1) * pageSize;
                const visible = new Set(matches.slice(first, first + pageSize));

                rows.forEach(function (row) {
                    row.classList.toggle('hidden', !visible.has(row));
                });

                if (matches.length === 0) {
                    info.textContent = 'No matching rows';
                } else {
                    info.textContent = 'Showing ' + (first + 1) + '-' + (first + visible.size) + ' of ' + matches.length;
                }
                renderPager(totalPages);
            }

            function reset() { state.page = 1; refresh(); }

            if (search) { search.addEventListener('input', reset); }
            sizeSelect.addEventListener('change', reset);
            return { refresh: refresh, reset: reset };
        }

        function isAIFilterActive() {
            return document.getElementById('aiFilterToggle').checked;
        }

        function toggleAIFilter() {
            const checkbox = document.getElementById('aiFilterToggle');
            const rows = document.querySelectorAll('#inventory-table tbody tr');
            let aiCount = 0;
            rows.forEach(function (row) {
                if (row.getAttribute('data-ai-model') === 'true') { aiCount++; }
            });

            // The AI Search Term Violations section follows the filter
            const violationsSection = document.querySelector('.violations-section');
            if (violationsSection) {
                violationsSection.style.display = checkbox.checked ? 'block' : 'none';
            }

            const description = document.getElementById('filterDescription');
            if (checkbox.checked) {
                description.innerHTML = 'Showing <span class="filter-count">' + aiCount + '</span> AI components only';
            } else {
                description.innerHTML = 'Showing all components';
            }

            if (tableControllers.inventory) { tableControllers.inventory.reset(); }
        }

        window.addEventListener('DOMContentLoaded', function () {
            tableControllers.inventory = createTableController({
                tableId: 'inventory-table', searchId: 'componentSearch', sizeId: 'inventoryPageSize',
                infoId: 'inventoryInfo', pagerId: 'inventoryPager', attr: 'data-component',
                extraFilter: function (row) { return !isAIFilterActive() || row.getAttribute('data-ai-model') === 'true'; }
            });
            tableControllers.violations = createTableController({
                tableId: 'violations-table', searchId: 'termSearch', sizeId: 'violationsPageSize',
                infoId: 'violationsInfo', pagerId: 'violationsPager', attr: 'data-term'
            });
            toggleAIFilter();
            if (tableControllers.violations) { tableControllers.violations.reset(); }
        });
'''


#------------------------------------------------------------------#
def generate_html_report(reportData):
    logger.info("    Entering generate_html_report")

    reportName = reportData["reportName"]
    projectName = reportData["topLevelProjectName"]
    projectID = reportData["projectID"]
    reportFileNameBase = reportData["reportFileNameBase"]
    reportTimeStamp = reportData["reportTimeStamp"]
    inventoryData = reportData["inventoryData"]
    searchTermViolations = reportData["searchTermViolations"]
    reportOptions = reportData["reportOptions"]
    showProjectColumn = len(reportData["projectList"]) > 1
    includeVulnerabilities = reportOptions["includeVulnerabilities"]
    showAIOnly = reportOptions["showAIComponentsOnly"]

    htmlFile = reportFileNameBase + ".html"

    try:
        html_ptr = open(htmlFile, "w", encoding="utf-8")
    except:
        logger.error("Failed to open htmlfile %s:" %htmlFile)
        raise

    html_ptr.write("<!DOCTYPE html>\n<html>\n<head>\n")
    html_ptr.write("    <meta charset='UTF-8'>\n")
    html_ptr.write("    <title>%s</title>\n" %escape(reportName))
    faviconUri = branding_data_uri("images/favicon-revenera.ico", "image/x-icon")
    if faviconUri:
        html_ptr.write("    <link rel='icon' href='%s'>\n" %faviconUri)
    html_ptr.write("    <style>\n%s\n%s    </style>\n" %(read_branding_css(), CSS))
    html_ptr.write("    <script>%s    </script>\n" %SCRIPT)
    html_ptr.write("</head>\n<body>\n")

    #---------------------------------------------------------------------------------------------------
    # Header and summary
    #---------------------------------------------------------------------------------------------------
    html_ptr.write("<div class='header'>\n")
    logoUri = branding_data_uri("images/logo_reversed.svg", "image/svg+xml")
    if logoUri:
        html_ptr.write("    <div class='logo'><img src='%s' alt='Revenera'></div>\n" %logoUri)
    html_ptr.write("    <div class='report-title'>%s</div>\n" %escape(reportName))
    html_ptr.write("</div>\n")

    html_ptr.write("<div class='content'>\n")
    html_ptr.write("<div class='project-info'>\n")
    html_ptr.write("    <p>Project: <strong>%s</strong> (ID: %s)</p>\n" %(escape(projectName), escape(str(projectID))))
    if showProjectColumn:
        html_ptr.write("    <p>Includes child projects</p>\n")
    html_ptr.write("    <p>Generated: %s</p>\n" %escape(reportTimeStamp))
    html_ptr.write("</div>\n")

    aiCountClass = "summary-value alert" if reportData["aiComponentCount"] else "summary-value"
    violationClass = "summary-value alert" if reportData["violationCount"] else "summary-value"
    html_ptr.write("<div class='summary'>\n")
    html_ptr.write("    <div class='summary-item'><div class='summary-label'>Total Components</div><div class='summary-value'>%s</div></div>\n" %reportData["totalComponents"])
    html_ptr.write("    <div class='summary-item'><div class='summary-label'>AI Components Detected</div><div class='%s'>%s</div></div>\n" %(aiCountClass, reportData["aiComponentCount"]))
    html_ptr.write("    <div class='summary-item'><div class='summary-label'>AI Term Violations</div><div class='%s'>%s</div></div>\n" %(violationClass, reportData["violationCount"]))
    html_ptr.write("</div>\n")

    html_ptr.write("<div class='filter-container'>\n")
    html_ptr.write("    <span class='filter-label'>Filter:</span>\n")
    html_ptr.write("    <label class='toggle-switch'><input type='checkbox' id='aiFilterToggle' onchange='toggleAIFilter()'%s><span class='slider'></span></label>\n" %(" checked" if showAIOnly else ""))
    html_ptr.write("    <span class='filter-label'>Show AI Components Only</span>\n")
    html_ptr.write("    <span class='filter-description' id='filterDescription'>Loading...</span>\n")
    html_ptr.write("</div>\n")

    #---------------------------------------------------------------------------------------------------
    # Inventory table
    #---------------------------------------------------------------------------------------------------
    write_table_toolbar(html_ptr, "componentSearch", "Search component name...", "inventoryPageSize", "inventoryInfo")
    html_ptr.write("<table id='inventory-table'>\n    <thead>\n        <tr>\n")
    if showProjectColumn:
        html_ptr.write("            <th>Project</th>\n")
    for header in ("Component", "Version", "License", "Approval Status", "AI Model", "Usage Guidance"):
        html_ptr.write("            <th>%s</th>\n" %header)
    if includeVulnerabilities:
        html_ptr.write("            <th>Vulnerabilities</th>\n")
    html_ptr.write("        </tr>\n    </thead>\n    <tbody>\n")

    for inventoryID, item in inventoryData.items():
        logger.debug("        Reporting for inventory item %s" %inventoryID)

        html_ptr.write("        <tr data-ai-model='%s' data-component='%s'>\n" %("true" if item["isAIModel"] else "false", escape(item["componentName"].lower(), quote=True)))
        if showProjectColumn:
            html_ptr.write("            <td>%s</td>\n" %escape(item["projectName"]))

        componentName = escape(item["componentName"])
        componentUrl = safe_url(item["componentUrl"])
        if componentUrl:
            html_ptr.write("            <td><a href='%s' class='component-link' target='_blank'>%s</a></td>\n" %(componentUrl, componentName))
        else:
            html_ptr.write("            <td>%s</td>\n" %componentName)

        if item["componentVersionName"]:
            html_ptr.write("            <td>%s</td>\n" %escape(item["componentVersionName"]))
        else:
            html_ptr.write("            <td><span class='version-na'>N/A</span></td>\n")

        licenseName = item["selectedLicenseName"]
        licenseUrl = safe_url(item["selectedLicenseUrl"])
        if not licenseName:
            html_ptr.write("            <td><span class='version-na'>Unknown</span></td>\n")
        elif licenseUrl:
            html_ptr.write("            <td><a href='%s' target='_blank'><span class='license'>%s</span></a></td>\n" %(licenseUrl, escape(licenseName)))
        else:
            html_ptr.write("            <td><span class='license'>%s</span></td>\n" %escape(licenseName))

        approvalStatus = item["approvalStatus"]
        statusClass = {"Approved": "status-approved", "Rejected": "status-rejected", "Not Reviewed": "status-notreviewed"}.get(approvalStatus, "")
        html_ptr.write("            <td class='%s'>%s</td>\n" %(statusClass, approvalStatus))

        if item["isAIModel"]:
            html_ptr.write("            <td><span class='ai-model-true'>TRUE</span></td>\n")
        else:
            html_ptr.write("            <td><span class='ai-model-false'>FALSE</span></td>\n")

        if item["usageText"]:
            html_ptr.write("            <td class='usage-guidance'>%s</td>\n" %usage_text.to_safe_html(item["usageText"]))
        else:
            html_ptr.write("            <td class='usage-guidance'><span class='version-na'>No guidance available</span></td>\n")

        if includeVulnerabilities:
            html_ptr.write("            <td>%s</td>\n" %("Yes" if item["hasVulnerabilities"] else "No"))

        html_ptr.write("        </tr>\n")

    html_ptr.write("    </tbody>\n</table>\n")
    html_ptr.write("<div class='pager' id='inventoryPager'></div>\n")

    #---------------------------------------------------------------------------------------------------
    # AI Search Term Violations
    #---------------------------------------------------------------------------------------------------
    html_ptr.write("<div class='violations-section'>\n")
    html_ptr.write("    <h2>&#9888; AI Search Term Violations</h2>\n")

    if searchTermViolations:
        html_ptr.write("    <div class='violations-banner'>%s AI-related search term(s) detected in scanned files.</div>\n" %len(searchTermViolations))
        write_table_toolbar(html_ptr, "termSearch", "Search term...", "violationsPageSize", "violationsInfo")
        html_ptr.write("    <table id='violations-table'>\n        <thead>\n            <tr>\n                <th>#</th>\n")
        if showProjectColumn:
            html_ptr.write("                <th>Project</th>\n")
        html_ptr.write("                <th>Search Term</th>\n                <th>File Path</th>\n            </tr>\n        </thead>\n        <tbody>\n")
        for index, violation in enumerate(searchTermViolations, start=1):
            html_ptr.write("            <tr data-term='%s'>\n                <td>%s</td>\n" %(escape(violation["searchTerm"].lower(), quote=True), index))
            if showProjectColumn:
                html_ptr.write("                <td>%s</td>\n" %escape(violation["projectName"]))
            html_ptr.write("                <td><span class='search-term-badge'>%s</span></td>\n" %escape(violation["searchTerm"]))
            html_ptr.write("                <td class='file-path-cell'>%s</td>\n            </tr>\n" %escape(violation["filePath"]))
        html_ptr.write("        </tbody>\n    </table>\n")
        html_ptr.write("    <div class='pager' id='violationsPager'></div>\n")
    else:
        html_ptr.write("    <div class='violations-banner clear'>No AI-related search terms were detected in scanned files.</div>\n")

    html_ptr.write("</div>\n")

    #---------------------------------------------------------------------------------------------------
    # Footer
    #---------------------------------------------------------------------------------------------------
    html_ptr.write("</div>\n")  # content
    html_ptr.write("<div class='report-footer'>\n")
    footerText = reportOptions.get("footerText", "")
    if footerText:
        html_ptr.write("    <p>%s</p>\n" %escape(footerText))
    html_ptr.write("    <p>Generated by Revenera Code Insight on %s | Report Version: %s</p>\n" %(escape(reportTimeStamp), _version.__version__))
    html_ptr.write("</div>\n")

    html_ptr.write("</body>\n</html>\n")
    html_ptr.close()

    logger.info("    Exiting generate_html_report")
    return htmlFile


#------------------------------------------------------------------#
def write_table_toolbar(html_ptr, searchId, placeholder, sizeId, infoId):
    '''Search box, rows-per-page selector and row count shown above a paginated table'''
    html_ptr.write("<div class='table-toolbar'>\n")
    html_ptr.write("    <input type='search' id='%s' placeholder='%s' autocomplete='off'>\n" %(searchId, placeholder))
    html_ptr.write("    <label>Rows per page <select id='%s'><option value='10'>10</option><option value='25' selected>25</option><option value='50'>50</option><option value='100'>100</option><option value='all'>All</option></select></label>\n" %sizeId)
    html_ptr.write("    <span class='table-info' id='%s'></span>\n" %infoId)
    html_ptr.write("</div>\n")


#------------------------------------------------------------------#
def read_branding_css():
    '''Standard Revenera report styling, embedded so the report stays self-contained'''
    try:
        with open(os.path.join(BRANDING_DIRECTORY, "css", "revenera_common.css"), "r", encoding="utf-8") as css_ptr:
            return css_ptr.read()
    except OSError:
        logger.warning("Unable to read the Revenera branding css")
        return ""


#------------------------------------------------------------------#
def branding_data_uri(relativePath, mimeType):
    try:
        with open(os.path.join(BRANDING_DIRECTORY, relativePath), "rb") as image_ptr:
            return "data:%s;base64,%s" %(mimeType, base64.b64encode(image_ptr.read()).decode("ascii"))
    except OSError:
        logger.warning("Unable to read the branding image %s" %relativePath)
        return ""


#------------------------------------------------------------------#
def safe_url(url):
    '''Only http(s) urls are turned into links'''
    if url and url.lower().startswith(("http://", "https://")):
        return escape(url, quote=True)
    return ""
