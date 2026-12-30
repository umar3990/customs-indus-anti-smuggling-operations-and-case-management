# I74a · Presentation snapshot

Requirement — a technical administrator can save the presentation database before practice and return to that point in the same local or hosted demo.

Acceptance criteria

1. Download a private snapshot containing application records, evidence bytes, roles and accounts. Keep its environment and database schema identifiable.
2. Review the saved date and case count before confirming replacement. Decline altered, incompatible or foreign snapshots. Replacement is atomic, signs users out and records the restore.
3. Keep this action off officer and production screens. Refreshing the application preserves the restored database.

Verification — export synthetic case evidence and account permissions, change them, restore using the dashboard, compare bytes and records, and repeat. Exercise denied, corrupt and incompatible uploads and check the screen at desktop and mobile sizes in both themes.

The snapshot covers database-backed data. Application releases, host settings and storage outside PostgreSQL are separate. Original case evidence and generated papers are stored in PostgreSQL. Restore requires the same environment, database configuration and Django secret key.

## Presentation walkthrough

1. Sign in as the technical administrator. Under **My workspace → Quick actions**, open **Presentation snapshot**. The Django administration home has the same link.
2. When the records are ready, choose **Download snapshot**. Keep the encrypted file privately. You can reuse the same file for multiple rehearsals.
3. Finish practice and ask other users to finish editing. In the same installation, choose the file and select **Review snapshot**. Check its saved time, case count and destination.
4. Choose **Restore this snapshot** and confirm. Sign in again using an account and password from the saved stage. The activity log identifies the administrator and snapshot restored.

Sessions are cleared. Application records, database-stored attachments and the database sequence positions return to their saved state. The existing installation secret protects the download. No new database migration, operator account or deployment secret is needed.
