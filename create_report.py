'''
Copyright 2026 Flexera Software LLC
See LICENSE.TXT for full license text
SPDX-License-Identifier: MIT

File : create_report.py
'''
import sys, os, logging, argparse, json, re, html
from datetime import datetime
import shutil
import upload_reports
import _version
import report_data
import report_artifacts
import report_errors
import report_archive

###################################################################################
# Test the version of python to make sure it's at least the version the script
# was tested on, otherwise there could be unexpected results
if sys.version_info < (3, 6):
    raise Exception("The current version of Python is less than 3.6 which is unsupported.")

scriptDirectory = os.path.dirname(os.path.realpath(__file__))
propertiesFile = os.path.join(scriptDirectory, "../server_properties.json")  # Created by installer or manually
logfileName = os.path.join(scriptDirectory, "_ai_component_detection_report.log")

###################################################################################
#  Set up logging handler to allow for different levels of logging to be capture
logging.basicConfig(format='%(asctime)s,%(msecs)-3d  %(levelname)-8s [%(filename)-30s:%(lineno)-4d]  %(message)s', datefmt='%Y-%m-%d:%H:%M:%S', filename=logfileName, filemode='w', level=logging.DEBUG)
logger = logging.getLogger(__name__)

logging.getLogger("urllib3").setLevel(logging.WARNING)  # Disable logging for requests module

####################################################################################
# Create command line argument options
parser = argparse.ArgumentParser(
    description="""Usage Examples:

Windows:
  python create_report.py -pid <projectID> -reportOpts "{\\"includeChildProjects\\": \\"True\\", \\"includeVulnerabilities\\": \\"False\\", \\"showAIComponentsOnly\\": \\"True\\"}"

Linux:
  python3 create_report.py -pid <projectID> -reportOpts '{"includeChildProjects":"True", "includeVulnerabilities":"False", "showAIComponentsOnly":"True"}'

Note:
  - The -pid flag is mandatory.
  - The -reportOpts flag is optional. Defaults: "includeChildProjects":"True", "includeVulnerabilities":"False", "showAIComponentsOnly":"True".
  Example: python3 create_report.py -pid <projectID>
"""
)
parser.add_argument('-pid', "--projectID", help="Project ID")
parser.add_argument("-rid", "--reportID", help="Report ID")
parser.add_argument("-authToken", "--authToken", help="Code Insight Authorization Token")
parser.add_argument("-reportOpts", "--reportOptions", help="Options for report content")

#----------------------------------------------------------------------#
def main():

    reportName = "SBOM AI Component Detection Report"
    reportVersion = _version.__version__

    logger.info("Creating %s - %s" %(reportName, reportVersion))
    print("Creating %s - %s" %(reportName, reportVersion))
    print("    Logfile: %s" %(logfileName))

    #####################################################################################################
    #  Code Insight System Information
    #  Pull the base URL from the same file that the installer is creating
    baseURL = "http://localhost:8888"   # Used if the server properties file is not available
    if os.path.exists(propertiesFile):
        try:
            with open(propertiesFile, "r") as file_ptr:
                configData = json.load(file_ptr)
            baseURL = configData["core.server.url"]
            logger.info("Using baseURL from properties file: %s" %propertiesFile)

            # Is there a self signed certificate to consider?
            if "core.server.certificate" in configData:
                certificatePath = configData["core.server.certificate"]
                os.environ["REQUESTS_CA_BUNDLE"] = certificatePath
                os.environ["SSL_CERT_FILE"] = certificatePath
                logger.info("Self signed certificate added to env")
        except Exception:
            logger.error("Unable to read properties file: %s" %propertiesFile)
    else:
        logger.info("Using default baseURL")

    # See what if any arguments were provided
    args = parser.parse_args()
    projectID = args.projectID if args.projectID is not None else sys.exit("Project ID -pid flag is mandatory")
    reportID = args.reportID
    authToken = args.authToken

    defaultReportOptions = '{"includeChildProjects":"True", "includeVulnerabilities":"False", "showAIComponentsOnly":"True"}'
    if args.reportOptions is not None:
        reportOptions = args.reportOptions
        if sys.platform.startswith("linux"):
            logger.info(f"Before Double Quote replacement: {reportOptions}")
            if '""' in reportOptions:
                reportOptions = reportOptions.replace('""', '"')[1:-1]
    else:
        reportOptions = defaultReportOptions
        logger.info(f"Using default report options: {reportOptions}")

    fileNameTimeStamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    reportTimeStamp = datetime.strptime(fileNameTimeStamp, "%Y%m%d-%H%M%S").strftime("%B %d, %Y at %H:%M:%S")
    reportOptions = verifyOptions(json.loads(reportOptions))

    logger.debug("Custom Report Provided Arguments:")
    logger.debug("    projectID:  %s" %projectID)
    logger.debug("    reportID:   %s" %reportID)
    logger.debug("    baseURL:  %s" %baseURL)
    logger.debug("    reportOptions:  %s" %reportOptions)

    reportData = {}
    reportData["projectID"] = projectID
    reportData["reportName"] = reportName
    reportData["reportOptions"] = reportOptions
    reportData["fileNameTimeStamp"] = fileNameTimeStamp
    reportData["reportTimeStamp"] = reportTimeStamp

    # Did we fail the options validation?
    if "errorMsg" in reportOptions.keys():

        reportFileNameBase = reportName.replace(" ", "_") + "-Creation_Error-" + fileNameTimeStamp

        reportData["errorMsg"] = reportOptions["errorMsg"]
        reportData["reportFileNameBase"] = reportFileNameBase

        reports = report_errors.create_error_report(reportData)
        print("    *** ERROR  ***  Error found validating report options")
    else:
        print("    Collect data for %s" %reportName)
        reportData = report_data.gather_data_for_report(projectID, reportData)
        print("    Report data has been collected")

        projectName = reportData["topLevelProjectName"]
        projectNameForFile = re.sub(r"[^a-zA-Z0-9]+", '-', projectName)  # Remove special characters from project name for artifacts

        # Are there child projects involved?  If so have the artifact file names reflect this fact
        if len(reportData["projectList"]) == 1:
            reportFileNameBase = projectNameForFile + "-" + str(projectID) + "-" + reportName.replace(" ", "_") + "-" + fileNameTimeStamp
        else:
            reportFileNameBase = projectNameForFile + "-with-children-" + str(projectID) + "-" + reportName.replace(" ", "_") + "-" + fileNameTimeStamp

        reportData["reportFileNameBase"] = reportFileNameBase

        # Was there any errors while collection the report data?
        if "errorMsg" in reportData.keys():
            reports = report_errors.create_error_report(reportData)
            print("    Error report artifacts have been created")
        else:
            reports = report_artifacts.create_report_artifacts(reportData)
            print("    Report artifacts have been created")

    print("    Create report archive for upload")
    uploadZipfile = report_archive.create_report_zipfile(reports, reportFileNameBase)
    print("    Upload zip file creation completed")

    if authToken is not None:
        upload_reports.upload_project_report_data(baseURL, projectID, reportID, authToken, uploadZipfile)
        print("    Report uploaded to Code Insight")

        # Remove the file since it has been uploaded to Code Insight
        try:
            os.remove(uploadZipfile)
        except OSError:
            logger.error("Error removing %s" %uploadZipfile)
            print("Error removing %s" %uploadZipfile)
    else:
        move_report_to_local_folder(uploadZipfile)

    logger.info("Completed creating %s" %reportName)
    print("Completed creating %s" %reportName)


#----------------------------------------------------------------------#
def move_report_to_local_folder(uploadZipfile):
    '''Offline mode. Keep the newest report in reportsBackup and archive any previous ones.'''
    reportsDirectory = os.path.join(scriptDirectory, "reportsBackup")
    os.makedirs(reportsDirectory, exist_ok=True)

    previousReports = [f for f in os.listdir(reportsDirectory) if os.path.isfile(os.path.join(reportsDirectory, f))]
    if previousReports:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backupDirectory = os.path.join(reportsDirectory, "Backup", "Backup_%s" %timestamp)
        os.makedirs(backupDirectory)
        for report in previousReports:
            shutil.move(os.path.join(reportsDirectory, report), os.path.join(backupDirectory, report))
            logger.info(f"Moved report {report} to backup directory")

    if os.path.exists(uploadZipfile):
        shutil.move(uploadZipfile, reportsDirectory)
        logger.info(f"Moved new report {uploadZipfile} to {reportsDirectory}")
        print("    Report available in %s" %reportsDirectory)
    else:
        logger.error(f"Report file {uploadZipfile} does not exist")
        print(f"Error: Report file {uploadZipfile} does not exist")


#----------------------------------------------------------------------#
def verifyOptions(reportOptions):
    '''
    Expected Options for report (all True/False):
        includeChildProjects, includeVulnerabilities, showAIComponentsOnly
    '''
    errorMsg = []
    trueOptions = ["true", "t", "yes", "y"]
    falseOptions = ["false", "f", "no", "n"]

    options = [
        ("includeChildProjects", "True", "including child projects"),
        ("includeVulnerabilities", "False", "including vulnerability data"),
        ("showAIComponentsOnly", "True", "showing AI components only"),
    ]

    for name, default, description in options:
        value = str(reportOptions.get(name, default))
        if value.lower() in trueOptions:
            reportOptions[name] = True
        elif value.lower() in falseOptions:
            reportOptions[name] = False
        else:
            errorMsg.append("Invalid option for %s: <b>%s</b>.  Valid options are <b>True/False</b>" %(description, html.escape(value)))

    if errorMsg:
        reportOptions["errorMsg"] = errorMsg

    return reportOptions


#----------------------------------------------------------------------#
if __name__ == "__main__":
    main()
