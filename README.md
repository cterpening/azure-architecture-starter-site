# Azure Architecture IaC Starters
This companion website links Microsoft Learn architectures to reviewed Terraform and Bicep starter READMEs in [AzureArchitecture](https://github.com/cterpening/AzureArchitecture). The featured cards also include Microsoft walkthroughs.

The “Browse all starters on GitHub” link opens the [full starter index](https://github.com/cterpening/AzureArchitecture#current-index), including starters outside the reviewed website mappings. Each starter README links to its `terraform/` and `bicep/` folders and any available Azure Verified Modules variants.

The browse snapshot was obtained from Microsoft Learn’s en-US Azure Architecture Browser on December 7, 2026. The website uses factual titles, categories and links; it does not copy architecture diagrams or tutorial code. The full Microsoft architecture collection also has guidance outside that browse index.

This is a static site. Serve this directory with a local static file server or publish from the root on GitHub Pages. No network request is needed for filtering the bundled catalog. There are no visitor analytics or paid dependencies.

The browser matches each architecture to its coverage record by exact Microsoft Learn URL. The generated `coverage.js` supplies starter names and README links, mapped formats and variant verification status. Refresh it with the [coverage exporter](https://github.com/cterpening/AzureArchitecture/blob/main/scripts/export-site-coverage.ps1).

To run the browser regression tests locally, install Python and run:

```sh
python -m pip install playwright
python -m playwright install chromium
python -m unittest discover -s tests
```
