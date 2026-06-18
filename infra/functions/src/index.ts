import * as functions from "firebase-functions/v1";
import * as admin from "firebase-admin";
import { Resend } from "resend";

admin.initializeApp();
const db = admin.firestore();
const resend = new Resend(functions.config().resend.api_key);

const STATS_DOC_PATH = "_admin/_stats";

async function updateUserCounters() {
  const [allUsers, pending, approved, rejected] = await Promise.all([
    db.collection("users").count().get(),
    db.collection("users").where("status", "==", "pending").count().get(),
    db.collection("users").where("status", "==", "approved").count().get(),
    db.collection("users").where("status", "==", "rejected").count().get(),
  ]);
  await db.doc(STATS_DOC_PATH).set(
    {
      users: {
        total: allUsers.data().count,
        pending: pending.data().count,
        approved: approved.data().count,
        rejected: rejected.data().count,
      },
    },
    { merge: true }
  );
}

async function updateConversionCounters() {
  const now = new Date();
  const thirtyDaysAgo = new Date(now.getTime() - 30 * 24 * 60 * 60 * 1000);

  const [total, recent] = await Promise.all([
    db.collection("conversions").count().get(),
    db.collection("conversions").where("created_at", ">=", thirtyDaysAgo).count().get(),
  ]);
  await db.doc(STATS_DOC_PATH).set(
    {
      conversions: {
        total: total.data().count,
        recent_30d: recent.data().count,
      },
    },
    { merge: true }
  );
}

export const onUserCounters = functions.firestore
  .document("users/{uid}")
  .onWrite(async () => {
    await updateUserCounters();
  });

export const onConversionCounters = functions.firestore
  .document("conversions/{conversionId}")
  .onWrite(async () => {
    await updateConversionCounters();
  });

export const recalculateCounters = functions.https.onRequest(async (_req, res) => {
  try {
    await Promise.all([updateUserCounters(), updateConversionCounters()]);
    res.json({ ok: true });
  } catch (err) {
    functions.logger.error("Counter recalculation failed:", err);
    res.status(500).json({ ok: false, error: String(err) });
  }
});

export const onUserStatusChange = functions.firestore
  .document("users/{uid}")
  .onWrite(async (change, context) => {
    const after = change.after.data();
    const before = change.before.data();

    if (!after) return;

    const wasApproved = before && before.status === "approved";
    const isNowApproved = after.status === "approved";

    const baseUrl = functions.config().app.base_url || "http://localhost:8000";

    if (isNowApproved && !wasApproved) {
      const loginUrl = `${baseUrl}/accounts/login/`;

      try {
        await resend.emails.send({
          from: functions.config().resend.from_email || "noreply@patentportal.com",
          to: [after.email],
          subject: "Your Patent Portal account has been approved",
          html: `
            <!DOCTYPE html>
            <html>
            <head><meta charset="utf-8"></head>
            <body style="margin:0;padding:0;background-color:#f3f4f6;font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif">
            <table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background-color:#f3f4f6;padding:32px 16px">
            <tr><td align="center">
            <table role="presentation" width="560" cellpadding="0" cellspacing="0" style="max-width:560px;width:100%">
            <tr><td style="padding:0 0 24px;text-align:center">
            <span style="font-size:22px;font-weight:700;color:#4f46e5">PatentPortal</span>
            </td></tr>
            <tr><td style="background-color:#ffffff;border-radius:12px;padding:40px 32px;text-align:left">
            <h2 style="margin:0 0 8px;font-size:20px;color:#111827">Welcome to PatentPortal</h2>
            <p style="margin:0 0 8px;font-size:14px;color:#6b7280;line-height:1.6">Hello ${after.display_name || after.email},</p>
            <p style="margin:0 0 24px;font-size:14px;color:#6b7280;line-height:1.6">Your account has been approved by an administrator. You can now log in and start using the Patent Family Portal.</p>
            <p style="text-align:center;margin:0 0 24px"><a href="${loginUrl}" style="display:inline-block;padding:12px 28px;background-color:#4f46e5;color:#ffffff;text-decoration:none;border-radius:8px;font-size:14px;font-weight:600">Log In to Your Account</a></p>
            <hr style="border:none;border-top:1px solid #e5e7eb;margin:24px 0">
            <p style="margin:0;font-size:12px;color:#9ca3af">If the button above does not work, copy this link:<br><a href="${loginUrl}" style="color:#4f46e5;text-decoration:underline">${loginUrl}</a></p>
            </td></tr>
            <tr><td style="padding:24px 0 0;text-align:center;font-size:12px;color:#9ca3af">
            &copy; PatentPortal &mdash; Patent Family Portal
            </td></tr>
            </table>
            </td></tr>
            </table>
            </body>
            </html>
          `,
        });
        functions.logger.info(`Approval email sent to ${after.email}`);
      } catch (err) {
        functions.logger.error(`Failed to send approval email to ${after.email}:`, err);
      }
    }

    const wasRejected = before && before.status === "rejected";
    const isNowRejected = after.status === "rejected";

    if (isNowRejected && !wasRejected) {
      const loginUrl = `${baseUrl}/accounts/login/`;

      try {
        await resend.emails.send({
          from: functions.config().resend.from_email || "noreply@patentportal.com",
          to: [after.email],
          subject: "Your Patent Portal account has been rejected",
          html: `
            <!DOCTYPE html>
            <html>
            <head><meta charset="utf-8"></head>
            <body style="margin:0;padding:0;background-color:#f3f4f6;font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif">
            <table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background-color:#f3f4f6;padding:32px 16px">
            <tr><td align="center">
            <table role="presentation" width="560" cellpadding="0" cellspacing="0" style="max-width:560px;width:100%">
            <tr><td style="padding:0 0 24px;text-align:center">
            <span style="font-size:22px;font-weight:700;color:#4f46e5">PatentPortal</span>
            </td></tr>
            <tr><td style="background-color:#ffffff;border-radius:12px;padding:40px 32px;text-align:left">
            <h2 style="margin:0 0 8px;font-size:20px;color:#111827">Account Registration Update</h2>
            <p style="margin:0 0 8px;font-size:14px;color:#6b7280;line-height:1.6">Hello ${after.display_name || after.email},</p>
            <p style="margin:0 0 8px;font-size:14px;color:#6b7280;line-height:1.6">Your Patent Portal account registration has been reviewed and was not approved at this time.</p>
            <p style="margin:0 0 24px;font-size:14px;color:#6b7280;line-height:1.6">If you believe this was a mistake, please contact an administrator. You may also <a href="${loginUrl}" style="color:#4f46e5;text-decoration:underline">try signing up again</a>.</p>
            </td></tr>
            <tr><td style="padding:24px 0 0;text-align:center;font-size:12px;color:#9ca3af">
            &copy; PatentPortal &mdash; Patent Family Portal
            </td></tr>
            </table>
            </td></tr>
            </table>
            </body>
            </html>
          `,
        });
        functions.logger.info(`Rejection email sent to ${after.email}`);
      } catch (err) {
        functions.logger.error(`Failed to send rejection email to ${after.email}:`, err);
      }
    }
  });
