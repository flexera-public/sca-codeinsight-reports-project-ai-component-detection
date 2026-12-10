# Changelog
All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]
### Added
- HTML report: pagination (rows-per-page selector and page buttons) on the component and AI search term violation tables
- HTML report: search box to filter components by name and a search box to filter violations by search term

### Fixed
- Usage Guidance HTML markup is rendered in the HTML report (only simple formatting tags are kept) and stripped to plain text in the XLSX report
- Vulnerabilities column shows "No" instead of an empty cell when a component has no vulnerabilities
- Report upload no longer leaves the zip file handle open, and the database helper process is stopped on exit

### Changed
- Removed unused queried fields, parameters and report data keys
- Report renamed to "SBOM AI Component Detection Report" (re-run registration to update the registered name)
- HTML report uses the standard Revenera branding (logo, header, colors, footer) and the XLSX report uses the same palette and a branded summary title

## [1.0.0]
### Added
- Initial release of the AI Component Detection Report
- AI component flag based on `INV_GRP.IS_AI_MODEL_`
- AI Search Term Violations with the matching file paths
- HTML and XLSX report artifacts
