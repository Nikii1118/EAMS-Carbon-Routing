# Data

Nothing in this folder is committed except this README and templates. Raw data
is downloaded by each user under the providers' own terms; scripts turn it into
the processed inputs the simulator reads.

## 1. Carbon intensity - Electricity Maps (required for `configs/real.yaml`)

The **free API tier only returns the last 24 hours**, so it cannot provide a
multi-month trace. Use the **free historical CSV datasets** instead:

1. Create a free account at <https://portal.electricitymaps.com/datasets>.
2. For each zone in `configs/real.yaml`, download the **hourly** dataset for
   **2024** (Year = 2024, Granularity = Hourly):

   | Region id (config) | Cloud region | Electricity Maps zone key |
   |---|---|---|
   | us-east-1 | N. Virginia | `US-MIDA-PJM` |
   | ca-central-1 | Montreal | `CA-QC` |
   | eu-central-1 | Frankfurt | `DE` |
   | eu-west-3 | Paris | `FR` |
   | eu-north-1 | Stockholm | `SE-SE3` |

   Check each zone key on the portal before downloading (search by name). The
   free tier allows **5 dataset downloads**, which is exactly these five zones -
   pick the right year and granularity before clicking download. Oregon
   (`US-NW-BPAT`) is in `configs/demo.yaml` and can be added if you have more
   downloads.
   Which grid zone a cloud region draws from is an assumption - state it in the
   paper (e.g. Ashburn, VA is in the PJM balancing area).
3. Put the CSV files in `data/raw/` (any file names).
4. Run
   ```bash
   python scripts/prepare_electricitymaps.py --config configs/real.yaml
   ```
   This writes `data/processed/carbon_hourly.csv`, a coverage report
   `data/processed/coverage.md`, and `data/raw/SHA256SUMS`.

**Signal.** `carbon.signal: direct` uses the operational (direct) carbon
intensity; `lca` uses life-cycle intensity. Say which in the paper. These are
*average* (location-based) intensities, not marginal ones. If you also have
WattTime marginal data, a second processed file lets you report both.

**Licence and citation.** The datasets are published under the Open Database
License (ODbL). Cite them as the portal asks, e.g.
*Electricity Maps (2025). {Zone} {Year} Hourly Carbon Intensity Data (Version …).
https://www.electricitymaps.com*. Before committing the raw or processed CSVs to
a public repo, check the ODbL attribution and share-alike terms; publishing the
checksums (`SHA256SUMS`) plus these instructions is always safe and lets anyone
verify they downloaded the same files.

**Live data (optional).** `scripts/fetch_electricitymaps_api.py` pulls the last
24 h from the API for the same zones (needs `ELECTRICITYMAPS_TOKEN`). Useful for
a live demo of the controller, not for the evaluation.

## 2. Inter-region latency (strongly recommended)

The default `network.model: geo` estimates RTT from great-circle distance
(fibre at about 200 km/ms, route inflation 1.6, plus 2 ms). User-to-region latency
drives the results, so for published numbers replace it with **measured RTTs**:

1. Fill `data/rtt_template.csv` (rows = user regions, columns = cloud regions,
   values = median RTT in ms). Sources: your own pings from small VMs in each
   region, or a published inter-region latency measurement - cite whichever you
   use and the measurement date.
2. Save it as `data/processed/rtt_ms.csv` and set in the config:
   ```yaml
   network:
     model: csv
     csv: data/processed/rtt_ms.csv
   ```

## 3. Workload (optional real trace)

`workload.source: synthetic` generates a two-peak diurnal curve. To use the shape
of a real production trace instead, download the **Azure Functions 2019 trace**
from <https://github.com/Azure/AzurePublicDataset> (files
`invocations_per_function_md.anon.dNN.csv`), place them in
`data/raw/azure_functions/`, and set
```yaml
workload:
  source: azure_functions
  trace_dir: data/raw/azure_functions
```
The trace supplies the time-of-day shape; absolute rates come from each user
region's `peak_rps`. Report both in the paper.
