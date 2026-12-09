# Google Cloud GenAI & Vertex AI: Hands-On Portal Procedures
================================================================================
A step-by-step, non-coding guide for navigating the **Google Cloud Console** web UI.
Covers project setup, enabling APIs, creating connections, configuring IAM security,
using Vertex AI Studio, and deploying Cloud Run services.

---

## 1. Google AI Studio API Key Setup (Local / Free Tier)

For running notebooks locally without a GCP billing account:
1. Open your browser and go to [aistudio.google.com](https://aistudio.google.com).
2. Sign in with your Google account.
3. Click **Get API key** on the left menu.
4. Click **Create API key** $\rightarrow$ select an existing GCP project or create a default one.
5. Copy the generated key (`AIzaSy...`).
6. Set it as an environment variable in your terminal:
   - **Windows PowerShell**: `$env:GEMINI_API_KEY="AIzaSy..."`
   - **Linux / macOS**: `export GEMINI_API_KEY="AIzaSy..."`

---

## 2. Enabling Required GCP APIs (Console GUI)

Before running Vertex AI, BigQuery ML, or Cloud Run, enable the underlying service APIs:
1. Open the [Google Cloud Console](https://console.cloud.google.com).
2. Select your target **GCP Project** from the top project dropdown.
3. Open the Navigation Menu (top left ☰) $\rightarrow$ go to **APIs & Services** $\rightarrow$ **Library**.
4. In the search box, search for and click **Enable** on each of these 4 APIs:
   - **Vertex AI API** (`aiplatform.googleapis.com`)
   - **BigQuery Connection API** (`bigqueryconnection.googleapis.com`)
   - **Cloud Run Admin API** (`run.googleapis.com`)
   - **Artifact Registry API** (`artifactregistry.googleapis.com`)

---

## 3. Creating a Cloud Storage Bucket (Console GUI)

Used for storing raw images, audio, PDFs, and training datasets:
1. Navigation Menu ☰ $\rightarrow$ **Cloud Storage** $\rightarrow$ **Buckets**.
2. Click **+ CREATE**.
3. **Name your bucket**: Enter a globally unique name (e.g., `my-project-genai-storage`).
4. **Location type**: Choose `Region` $\rightarrow$ select the same region as your BigQuery dataset
   (e.g., `us-central1`).
5. **Storage class**: Choose `Standard`.
6. **Access control**: Choose `Uniform` (recommended for enterprise security).
7. Click **CREATE**.
8. Click into your new bucket $\rightarrow$ click **Upload files** or **Upload folder** to add images or documents.

---

## 4. Creating BigQuery Cloud Resource Connection (Console GUI)

BigQuery needs a secure connection to talk to Vertex AI and Cloud Storage:
1. Navigation Menu ☰ $\rightarrow$ **BigQuery** $\rightarrow$ **BigQuery Studio**.
2. In the Explorer pane, click **+ ADD** (top of explorer).
3. Select **Connections to external data sources**.
4. Fill in the connection form:
   - **Connection type**: Select `Vertex AI remote models, remote functions and BigLake (Cloud Resource)`.
   - **Connection ID**: Enter `vector_conn`.
   - **Location type**: Select `Region` $\rightarrow$ match your dataset region (e.g., `us-central1`).
5. Click **CREATE CONNECTION**.
6. In Explorer, expand **External Connections** $\rightarrow$ click `vector_conn`.
7. Under Connection details, copy the **Service Account ID**:
   - Format: `bqcx-1234567890-abcd@gcp-sa-bigquery-condel.iam.gserviceaccount.com`.

---

## 5. Granting IAM Permissions to the Connection (Console GUI)

The connection's service account must be given permission to run models and read storage:

### Step 5.1: Grant Vertex AI Access (Project Level)
1. Navigation Menu ☰ $\rightarrow$ **IAM & Admin** $\rightarrow$ **IAM**.
2. Click **GRANT ACCESS** (near top).
3. In **New principals**, paste the copied Service Account ID (`bqcx-...`).
4. In **Select a role**, choose:
   - Role: **Vertex AI User** (`roles/aiplatform.user`).
5. Click **SAVE**.

### Step 5.2: Grant Storage Read Access (Bucket Level)
1. Navigation Menu ☰ $\rightarrow$ **Cloud Storage** $\rightarrow$ **Buckets**.
2. Click on your bucket name (`my-project-genai-storage`).
3. Click the **PERMISSIONS** tab $\rightarrow$ click **GRANT ACCESS**.
4. In **New principals**, paste the same Service Account ID (`bqcx-...`).
5. In **Select a role**, choose:
   - Role: **Storage Object Viewer** (`roles/storage.objectViewer`).
6. Click **SAVE**.

---

## 6. Using Vertex AI Studio (No-Code Prompt Playground)

To design, test, and tune prompts before writing any Python code:
1. Navigation Menu ☰ $\rightarrow$ **Vertex AI** $\rightarrow$ **Vertex AI Studio**.
2. Under Generative AI Studio, click **Freeform** or **Chat**.
3. **Configure Model**: In the right sidebar:
   - Select model: `gemini-2.5-flash`.
   - Adjust sliders:
     - **Temperature**: `0.0` (for factual/SQL) or `1.0` (for creative writing).
     - **Top-P**: `0.8` to `0.95`.
     - **Output token limit**: e.g., `1024`.
4. **System Instructions**: Enter persona rules in the System Instructions box.
5. **Test**: Type a prompt in the central box and click **SUBMIT**.
6. **Export Code**: Click the **< > GET CODE** button at the top right $\rightarrow$ select
   **Python** to copy working SDK syntax.

---

## 7. Creating an Artifact Registry Docker Repository (Console GUI)

To store container images for Cloud Run apps:
1. Navigation Menu ☰ $\rightarrow$ **Artifact Registry** $\rightarrow$ **Repositories**.
2. Click **+ CREATE REPOSITORY**.
3. **Name**: Enter `app-repo`.
4. **Format**: Select `Docker`.
5. **Mode**: `Standard`.
6. **Location type**: Select `Region` $\rightarrow$ `us-central1`.
7. Click **CREATE**.

---

## 8. Deploying a Web App to Cloud Run (Console GUI)

To deploy an interactive Streamlit or web container to a public live URL:
1. Navigation Menu ☰ $\rightarrow$ **Cloud Run** $\rightarrow$ **Services**.
2. Click **+ CREATE SERVICE**.
3. **Deploy one revision from an existing container image**:
   - Click **SELECT** $\rightarrow$ browse your Artifact Registry image (`app-repo/gemini-streamlit-app:v1`).
4. **Service name**: Enter `gemini-assistant-app`.
5. **Region**: Select `us-central1`.
6. **Authentication**: Choose `Allow unauthenticated invocations` (for public web access).
7. Click **Container(s), Volumes, Networking, Security** to expand advanced settings:
   - **Container port**: Enter `8080`.
   - **Memory**: Select `1 GiB` or `2 GiB`.
   - **CPU**: Select `1`.
8. Click **CREATE**.
9. Once the green checkmark appears, copy the live **URL** (e.g., `https://gemini-assistant-app-xyz-
   uc.a.run.app`) to open the app in your browser.

---

## 9. Cloud Shell & gcloud CLI Essentials

Foundational verification commands inside Google Cloud Shell:

### Step 9.1: Verify Active Authentication
Check which Google account / identity is currently active:
```bash
gcloud auth list
```
* Shows an asterisk (`*`) next to the active credential identity executing commands.

### Step 9.2: Inspect Active Project Context
Verify which GCP Project ID your CLI session targets:
```bash
gcloud config list project
```
* Confirms your working project context so resources aren't provisioned in the wrong project.

### Step 9.3: Set & Inspect Default Region and Zone
Avoid passing `--region` or `--zone` flags repeatedly:
```bash
# 1. Set & verify Region (geographic area, e.g. us-west1)
gcloud config set compute/region us-west1
gcloud config get-value compute/region

# 2. Set & verify Zone (isolated data center inside region, e.g. us-west1-a)
gcloud config set compute/zone us-west1-a
gcloud config get-value compute/zone
```
* **Region vs. Zone rule**: A **Region** is a broad geographic location (e.g. Oregon). A **Zone** is an isolated physical failure domain / data center *within* that region. Subscribing resources across multiple zones within one region protects against data center outages.

### Step 9.4: Inspect Project Details & Set Environment Variables
Avoid hardcoding project IDs or zones in scripts:
```bash
# 1. Inspect project quotas, metadata, and default region/zone
gcloud compute project-info describe --project $(gcloud config get-value project)

# 2. Export dynamic bash environment variables using command substitution $(...)
export PROJECT_ID=$(gcloud config get-value project)
export ZONE=$(gcloud config get-value compute/zone)

# 3. Verify environment variables are populated
echo -e "PROJECT ID: $PROJECT_ID\nZONE: $ZONE"
```
* **Pro-tip**: `$(...)` evaluates the nested `gcloud` command first and assigns its text output directly to the bash variable.

### Step 9.5: Compute Instances & Advanced Filtering
List and filter Compute Engine instances:
```bash
# 1. List all VM instances across zones
gcloud compute instances list

# 2. Filter specifically by instance name (WHERE name = 'gcelab2')
gcloud compute instances list --filter="name=('gcelab2')"

# 3. SSH into the instance
gcloud compute ssh gcelab2 --zone $ZONE

# 4. Inside VM: install Nginx web server on port 80
sudo apt update && sudo apt install -y nginx
exit
```

### Step 9.6: Network Tags & Ingress Firewall Rules
Opening web ports to external internet traffic:
```bash
# 1. Attempt curl before firewall rule (WILL FAIL / HANG)
curl http://$(gcloud compute instances list --filter=name:gcelab2 --format='value(EXTERNAL_IP)')

# 2. Add network tags to the VM instance (attaches a target label)
gcloud compute instances add-tags gcelab2 --tags http-server,https-server

# 3. Create firewall rule allowing incoming TCP port 80 traffic for tagged instances
gcloud compute firewall-rules create default-allow-http \
    --direction=INGRESS \
    --priority=1000 \
    --network=default \
    --action=ALLOW \
    --rules=tcp:80 \
    --source-ranges=0.0.0.0/0 \
    --target-tags=http-server

# 4. Verify firewall rule exists & curl again (SUCCEEDS!)
gcloud compute firewall-rules list --filter=ALLOW:'80'
curl http://$(gcloud compute instances list --filter=name:gcelab2 --format='value(EXTERNAL_IP)')
```
* **Firewall Logic**: Ingress (incoming) traffic to port 80 is blocked by default. You tag the VM (`http-server`) and point a firewall rule to that tag (`--target-tags=http-server`) allowing `0.0.0.0/0` (any IP).

### Step 9.7: Cloud Logging CLI Inspection
Inspect system and resource activity logs:
```bash
# 1. List active log streams
gcloud logging logs list
gcloud logging logs list --filter="compute"

# 2. Read recent activity logs specifically for Compute Engine
gcloud logging read "resource.type=gce_instance" --limit 5
```

---

## 10. Compute Engine VM Creation (Console GUI vs. gcloud CLI)

### Step 10.1: Console GUI VM Creation & Automatic Tagging
1. Navigation Menu ☰ $\rightarrow$ **Compute Engine** $\rightarrow$ **VM instances** $\rightarrow$ Click **Create Instance**.
2. **Name**: `gcelab` | **Region**: `us-east4` | **Zone**: `us-east4-c`.
3. **Machine Configuration**: Series `E2`, Machine Type `e2-medium` (2 vCPU, 4 GB RAM).
4. **Boot Disk**: Debian GNU/Linux 12 (bookworm), 10 GB Balanced Persistent Disk.
5. **Firewall**: Check **Allow HTTP traffic**.
   * *Under the hood*: Checking this automatically applies the `http-server` network tag to the VM so port 80 traffic can reach it.
6. Click **Create**, then click **SSH** in the browser to connect directly.

### Step 10.2: NGINX Web Server Verification
Run inside the VM's SSH terminal:
```bash
# Update package repos and install NGINX web server
sudo apt-get update
sudo apt-get install -y nginx

# Verify master and worker processes are active
ps auwx | grep nginx
```
* Browse to `http://<EXTERNAL_IP>` to see the default "Welcome to nginx!" page.

### Step 10.3: Architecture Scope Rules (Zonal vs. Regional)
* **Zonal Rule**: VMs and Persistent Disks are **zonal resources**. To attach a disk to a VM, both **must reside in the exact same zone** (e.g. `us-east4-c`).
* **Regional Rule**: Static external IP addresses are **regional resources**. The static IP and the VM **must be in the same region** (e.g. `us-east4`).

