# Azure Architecture IaC Starters
This companion website links Microsoft Learn architectures to reviewed Terraform and Bicep starter READMEs in [AzureArchitecture](https://github.com/cterpening/AzureArchitecture). The featured cards also include Microsoft walkthroughs.

The homepage’s **Browse all starters** button opens the [starter directory](starters.html). Each title links directly to its GitHub README, where visitors can choose Terraform, Bicep or available Azure Verified Modules variants. The directory includes historical titles that share a starter.

The roadmap combines the December 7, 2026 en-US Microsoft Learn Browse snapshot with additional Architecture Center articles that have reviewed starter mappings. Open scenarios show the next implementation step and links to related starter code where reviewers identified it. The coverage filters also identify guidance articles.

This is a static site. Serve this directory with a local static file server or publish from the root on GitHub Pages. No network request is needed for filtering the bundled catalog. There are no visitor analytics or paid dependencies.

To refresh both the directory and the roadmap from a sibling AzureArchitecture checkout, run these commands from the site repository. They read the [public starter index](https://github.com/cterpening/AzureArchitecture#current-index) and the [reviewed article mappings](https://github.com/cterpening/AzureArchitecture/blob/main/catalog/site-coverage.md).

```sh
python scripts/build_directory.py ../AzureArchitecture/README.md
python scripts/build_worklist.py ../AzureArchitecture/catalog/architecture-center-inventory.json
pwsh -NoProfile -File ../AzureArchitecture/scripts/export-site-coverage.ps1 -OutputPath coverage.js
```

To run the browser regression tests locally, install Python and run:

```sh
python -m pip install playwright
python -m playwright install chromium
python -m unittest discover -s tests
```
