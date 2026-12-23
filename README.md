# Customer segments

Explore buying patterns in an 800-customer synthetic sample or upload an anonymous customer summary. The sample is generated locally with a fixed seed. No dataset, credentials or external API is needed.

## Run locally

Use Python 3.14 with the dependencies in requirements.txt. From the folder containing app.py, run the following in PowerShell.

```powershell
python -m streamlit run app.py --server.address 127.0.0.1 --server.port 8501
```

Open http://127.0.0.1:8501 in a browser. Stop a foreground server with Ctrl+C. On a fresh machine, after approving package installation, create and activate a virtual environment and run `python -m pip install -r requirements.txt` before starting.

## Explore and test

1. Select Sample data. Expect 800 customers and four recommended groups. Compare customer counts with revenue and switch the map to PCA projection.
2. Change the segment count to three, then choose a group in Segment details. Check that the customer table and averages change. Download a segment or the full assignment table.
3. In Explore data, change the measure to spend. Check the distribution, summary statistics and correlations.
4. In Model quality, compare scores across counts. For the four-group sample expect silhouette about 0.779, Davies-Bouldin about 0.301 and Calinski-Harabasz about 7250.14.
5. Download the sample CSV and upload it again. Expect the same groups. Remove the orders column to check the validation message.

For automated tests run `python -m unittest -v` in the development project root. The test module stays outside the deployment bundle.

## CSV format

Use a UTF-8 comma-separated file up to 2 MB with 10–5,000 rows covering the same 365-day period. Use only anonymous identifiers. Uploaded data is processed on the Streamlit server and held in session memory. The application does not save uploads to disk. Exported files include customer IDs, so handle them accordingly.

| Column | Meaning |
| --- | --- |
| customer_id | Unique nonempty anonymous identifier, preserved as text |
| days_since_purchase | Whole days since the latest order, 0–364 |
| orders | Positive whole number of orders |
| spend | Total USD spent, zero or higher, without symbols or thousands separators |

Cleaning trims IDs, parses numeric fields, drops invalid records and collapses duplicate summaries. Conflicting valid records for one ID require correction. At least ten valid customers and three distinct patterns are needed. Extra columns are ignored. Exported IDs starting with a spreadsheet formula character receive a leading apostrophe.

## Method and interpretation

The model applies log(1+x) to reduce skew and standardizes all three measures. PCA retains at least 90% of variance with a minimum of two axes. K-Means uses 20 initializations and seed 42 for each candidate count from 2 to 8, limited to fewer than the distinct projected patterns. All scores use the retained components. The default maximizes silhouette. Higher Calinski-Harabasz and lower Davies-Bouldin also indicate better separation relative to within-group variation.

Letters rank groups by average spend within each fit. They can change with new data or settings. Recency labels use group averages. Review small groups and extreme values before using the results. Synthetic results demonstrate the workflow and do not establish real-world effectiveness.

## Deployment preparation

Use the contents of the deployment folder as the application root, including the hidden .streamlit directory. Configure a Python 3.14 environment with requirements.txt and app.py as the entry point. For a host requiring a start command, use `python -m streamlit run app.py --server.address 0.0.0.0 --server.port $PORT` in a shell where the host supplies PORT. Use the loopback command above for local previews.

Before sharing, decide who may access uploads and exports. Use synthetic data for a public demonstration. After approval to publish, deploy and repeat the manual checks on the hosting provider's URL before sharing it. The local URL works only on the computer running the server.
