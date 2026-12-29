# CloudCost Sentinel report

**Estimated monthly waste:** $16.65 across 4 finding(s)

| Type | Resource | Region | Est. $/month | Auto-fix | Reason |
|---|---|---|---|---|---|
| ebs_volume | vol-b6b550a625b9882c9 | us-east-1 | 8.00 | yes | Unattached gp3 volume (100 GB) |
| ebs_volume | vol-bc75f43cf5be5f9ac | us-east-1 | 5.00 | yes | Unattached gp2 volume (50 GB) |
| elastic_ip | eipalloc-9c3b4360f6d308f91 | us-east-1 | 3.65 | yes | Elastic IP 127.207.184.117 is not associated |
| s3_bucket | old-logs-bucket | global | 0.00 | no | Bucket has no lifecycle policy to expire or archive old objects |
