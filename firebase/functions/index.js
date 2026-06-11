const functions = require("firebase-functions");
const admin = require("firebase-admin");
const { Resend } = require("resend");

admin.initializeApp();
const resend = new Resend(functions.config().resend.api_key);

exports.onUserStatusChange = functions.firestore
  .document("users/{uid}")
  .onWrite(async (change, context) => {
    const after = change.after.data();
    const before = change.before.data();

    if (!after) return;

    const wasApproved = before && before.status === "approved";
    const isNowApproved = after.status === "approved";

    if (isNowApproved && !wasApproved) {
      const loginUrl = `${functions.config().app.base_url || "http://localhost:8000"}/accounts/login/`;

      try {
        await resend.emails.send({
          from: functions.config().resend.from_email || "noreply@patentportal.com",
          to: [after.email],
          subject: "Your Patent Portal account has been approved",
          html: `
            <h2>Account Approved</h2>
            <p>Hello ${after.display_name || after.email},</p>
            <p>Your Patent Portal account has been approved by an administrator.</p>
            <p><a href="${loginUrl}">Click here to log in</a> and start using the portal.</p>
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
      try {
        await resend.emails.send({
          from: functions.config().resend.from_email || "noreply@patentportal.com",
          to: [after.email],
          subject: "Your Patent Portal account has been rejected",
          html: `
            <h2>Account Rejected</h2>
            <p>Hello ${after.display_name || after.email},</p>
            <p>Your Patent Portal account registration has been rejected by an administrator.</p>
            <p>If you believe this was a mistake, please contact an administrator.</p>
          `,
        });
        functions.logger.info(`Rejection email sent to ${after.email}`);
      } catch (err) {
        functions.logger.error(`Failed to send rejection email to ${after.email}:`, err);
      }
    }
  });
