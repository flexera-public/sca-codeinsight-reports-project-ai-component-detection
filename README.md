# sca-codeinsight-reports-project-ai-component-detection

Custom report for Revenera's Code Insight that detects AI components within a project. It reports:

- **Components** - every published inventory item, flagged as an AI component when `PSE_INVENTORY_GROUPS.IS_AI_MODEL_` is true.
- **AI Search Term Violations** - scanned files that matched one of the AI search terms listed below.

Child projects (recursively) can be included. Data is read directly from the Code Insight database through `DbConnection.jar`, so the Code Insight server does not need to be running to generate the report.

Both a self-contained HTML report (no CDN dependencies) and an Excel report are produced. The HTML report defaults to showing AI components only, with a toggle to show everything.

## AI Search Terms

Matches are compared case insensitively against the search term results of the project's scans. The list is defined by `AI_SEARCH_TERMS` in [report_data.py](report_data.py):

	MODEL_PATH, model=, pipeline, tokenizer.encode(, from_pretrained, from transformers, from openai,
	pip install vllm, vllm serve, docker model, sglang, OPENAI_BASE_URL, OPENAI_API_KEY

The search terms must also be configured in the Code Insight scan settings for them to be matched during a scan.

## Prerequisites

- Code Insight 2025 R3 or later (provides `samples/customreport_helper/DbConnection.jar`)
- Java available through `JAVA_HOME`, the Code Insight `jre` folder, or `user_java_path` in [report_data_db.py](report_data_db.py)
- Python 3.6+ and the modules in [requirements.txt](requirements.txt)

		pip install -r requirements.txt

This repository should be cloned into the **$CODEINSIGHT_INSTALLDIR/custom_report_scripts** directory.

## Report Options

| Option | Default | Description |
|--|--|--|
| includeChildProjects | True | Include data from child projects |
| includeVulnerabilities | False | Add a column showing if a component has vulnerabilities |
| showAIComponentsOnly | True | Initial state of the "Show AI Components Only" filter in the HTML report |
| footerText | | Optional text for the HTML report footer |

## Offline Mode

Windows:

	python create_report.py -pid <projectID> -reportOpts "{\"includeChildProjects\": \"True\", \"includeVulnerabilities\": \"False\", \"showAIComponentsOnly\": \"True\"}"

Linux:

	python3 create_report.py -pid <projectID> -reportOpts '{"includeChildProjects":"True","includeVulnerabilities":"False","showAIComponentsOnly":"True"}'

Only `-pid` is mandatory. The generated zip is placed in `reportsBackup`; previous reports are moved to `reportsBackup/Backup`.

## Registration

Create **server_properties.json** in the **$CODEINSIGHT_INSTALLDIR/custom_report_scripts/** directory:

	{
	    "core.server.url": "http://localhost:8888",
	    "core.server.token": "Admin authorization token from Code Insight"
	}

Then register the report:

	python registration.py -reg

To unregister or update the configuration use `-unreg` or `-update`. Option defaults are set in [registration_config.json](registration_config.json).

## Report Contents

**HTML** - summary (total components, AI components, AI term violations), AI filter toggle, components table with a component name search box and pagination (project, component, version, license, approval status, AI model, usage guidance, optional vulnerabilities) and the AI Search Term Violations table (also with a search term search box and pagination). Usage guidance keeps its basic formatting (bold, line breaks, lists). The violations section is shown together with the AI filter.

**XLSX** - usage guidance is written as plain text; `Summary`, `Project Hierarchy` (only with child projects), `Components` and `AI Search Term Violations` worksheets, all with filters.

## License

[MIT](LICENSE.TXT)
