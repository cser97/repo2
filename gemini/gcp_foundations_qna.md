# Google Cloud Computing Foundations: Knowledge Bank (Q&A)
================================================================================
**Course**: Google Cloud Computing Foundations: Cloud Computing Fundamentals (#153)  
**Module**: Cloud Computing Fundamentals & Google Cloud Infrastructure  
**Last Updated**: November 28, 2026

---

## Module Assessment 1: Cloud & Platform Fundamentals

### Q1. Resource Hierarchy Foundation
In the Google Cloud resource hierarchy, into which entity are resources directly organized?
* [ ] Zones
* [x] **Projects**
* [ ] Organization node
* [ ] Folders

> **Key Takeaway**: All Google Cloud resources (VMs, Cloud Storage buckets, BigQuery datasets) must belong to exactly one **Project**. Folders and Organizations are optional groupings above projects for IAM inheritance.

---

### Q2. Cloud SDK Tooling
Which command line tool is part of the Google Cloud SDK?
* [ ] Git
* [ ] Bash
* [ ] SSH
* [x] **bq**

> **Key Takeaway**: The official Google Cloud SDK consists of `gcloud` (general management), `gsutil` (Cloud Storage), and `bq` (BigQuery). Git, Bash, and SSH are general OS utilities.

---

### Q3. Billing & Resource Protection
Which billing tool is designed to prevent the over-consumption of resources due to an error or a malicious attack?
* [ ] Budgets
* [ ] Alerts
* [ ] Reports
* [x] **Quotas**

> **Key Takeaway**: **Quotas** are hard operational limits that prevent unintentional runaway scaling or denial-of-service/billing attacks. Budgets and Alerts only notify you via email/PubSub after spend occurs; they do not cap or halt resource consumption.

---

### Q4. Project Identifiers & Uniqueness
Which project identifier does not need to be globally unique?
* [ ] Project number
* [ ] Project ID
* [x] **Project name**

> **Key Takeaway**: 
> * **Project Name**: User-assigned display string; does NOT need to be globally unique (mutable).
> * **Project ID**: Permanent, globally unique across all of Google Cloud (immutable).
> * **Project Number**: Automatically assigned, globally unique 12-digit number (immutable).

---

### Q5. Service APIs Purpose
What is the purpose of APIs offered by various Google Cloud services?
* [ ] APIs provide Google Cloud console access through a simple web-based graphical user interface.
* [ ] APIs provide monthly pricing discounts.
* [x] **APIs allow code to be written to control Google Cloud services.**
* [ ] APIs allow physical access to data centers.

> **Key Takeaway**: Google Cloud APIs are programmatic RESTful/gRPC endpoints that allow applications, client libraries (Python, Go, Java), and automation scripts to create, configure, and manage GCP resources programmatically.

---

## Module Assessment 2: Compute Engine & Infrastructure

### Q6. VM Creation Access Points
Through which of the following ways can you create a VM instance in Compute Engine? (Select multiple)
* [x] **The Google Cloud console (Web GUI)**
* [x] **The `gcloud` command line tool (CLI)**
* [x] **Compute Engine REST API / Client Libraries**

> **Key Takeaway**: Compute Engine instances can be provisioned through the interactive Cloud Console, the `gcloud compute instances create` CLI command, or automated infrastructure code targeting the REST API.

---

### Q7. Zonal vs. Regional Resource Scope (Architecture Rule)
Which statement correctly describes resource placement constraints in Google Cloud Compute Engine?
* [ ] A persistent disk can be attached to a VM located in any zone within the same continent.
* [x] **To attach a persistent disk to a VM, both the disk and the VM must reside in the exact same zone.**
* [ ] Static IP addresses are global and do not depend on region.

> **Key Takeaway**: 
> * **Zonal Resources** (VMs, Persistent Disks): Must be in the **same zone** to attach to each other.
> * **Regional Resources** (Static External IPs, Subnets): Must be in the **same region** as the VM.

