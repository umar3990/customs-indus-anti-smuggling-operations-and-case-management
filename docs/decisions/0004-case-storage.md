# Persist demo case files with the case database

**Date** 2026-12-27

**Status** Implemented for review. Narrows the attachment storage choice in [0001](0001-demo-architecture.md) for synthetic intake only.

## Context

The owner requires original uploads and generated papers to survive application restarts and redeployments locally and on Render. The demo has PostgreSQL and no confirmed private bucket. A disposable container filesystem loses files on replacement.

## Options

Private object storage scales beyond a small database and remains the intended large-file architecture. It needs provisioning, access control and a separate restore procedure. A PostgreSQL binary column works with the current deployment and lets the record and original commit together. It consumes database capacity.

## Decision and consequences

I22 and I27 use PostgreSQL for original bytes, metadata, versions and generated PDFs. Only application-authorized downloads can return the bytes. The case workspace bypasses the optional Django media backend. List queries defer the content column. Each download checks length and SHA-256. There is no ordinary update or delete endpoint for stored originals. These controls do not guarantee authenticity, protect against a privileged database administrator or replace backups.

Uploads are limited to 8 MiB each. Image decoding and PDF and MP4 structural checks are preliminary validation, not malware scanning. Use only synthetic content. The application does not sign documents or establish legal service. Larger files, real evidence or expansion require departmental authorization, a reviewed storage and retention policy, malware controls, independent integrity and audit protection, and tested backup and restore. Retain the original bytes and verify all digests during any future migration.
