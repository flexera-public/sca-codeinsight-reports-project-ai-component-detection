'''
Copyright 2026 Flexera Software LLC
See LICENSE.TXT for full license text
SPDX-License-Identifier: MIT

File : report_errors.py
'''

import logging
from html import escape

import _version

logger = logging.getLogger(__name__)

#--------------------------------------------------------------------------------#
def create_error_report(reportData):
    logger.info("Entering create_error_report")

    htmlFile = generate_error_report(reportData)

    reports = {}
    reports["viewable"] = htmlFile
    reports["allFormats"] = [htmlFile]

    return reports

#------------------------------------------------------------------#
def generate_error_report(reportData):
    logger.info("    Entering generate_error_report")

    reportName = reportData["reportName"]
    htmlFile = reportData["reportFileNameBase"] + ".html"
    reportTimeStamp = reportData["reportTimeStamp"]

    with open(htmlFile, "w", encoding="utf-8") as html_ptr:
        html_ptr.write("<!DOCTYPE html>\n<html>\n<head>\n")
        html_ptr.write("    <meta charset='UTF-8'>\n")
        html_ptr.write("    <title>%s</title>\n" %escape(reportName))
        html_ptr.write("    <style>body { font-family: 'Segoe UI', Tahoma, sans-serif; margin: 0; } "
                       ".header { background-color: #323E48; border-bottom: 4px solid #1ED65F; padding: 16px 24px; margin-bottom: 18px; } "
                       ".header h1 { margin: 0; font-size: 22px; color: #1ED65F; text-transform: uppercase; } "
                       ".error { border-left: 4px solid #C00000; padding: 10px 20px; margin: 0 24px; background-color: #F9E6E6; color: #323E48; } "
                       ".footer { text-align: center; margin-top: 20px; padding: 18px; background-color: #EBEBEB; color: #323E48; font-size: 13px; }</style>\n")
        html_ptr.write("</head>\n<body>\n")
        html_ptr.write("<div class='header'><h1>%s</h1></div>\n" %escape(reportName))
        html_ptr.write("<div class='error'>\n<h2>Error creating report!</h2>\n")
        # Messages are built by this report and may contain simple markup such as <b>
        for message in reportData["errorMsg"]:
            html_ptr.write("<p>%s</p>\n" %message)
        html_ptr.write("</div>\n")
        html_ptr.write("<div class='footer'>Generated on %s | Report Version: %s</div>\n" %(escape(reportTimeStamp), _version.__version__))
        html_ptr.write("</body>\n</html>\n")

    logger.info("    Exiting generate_error_report")
    return htmlFile
