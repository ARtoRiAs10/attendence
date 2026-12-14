import nodemailer from "nodemailer";
import Mail from "nodemailer/lib/mailer";
import SMTPTransport from "nodemailer/lib/smtp-transport";

let transport: ReturnType<typeof nodemailer.createTransport> | null = null;

function getTransport() {
  if (!transport) {
    transport = nodemailer.createTransport({
      host: process.env.MAIL_HOST,
      port: process.env.MAIL_PORT ? Number(process.env.MAIL_PORT) : undefined,
      secure: process.env.NODE_ENV === "production",
      auth: process.env.MAIL_USER
        ? { user: process.env.MAIL_USER, pass: process.env.MAIL_PASSWORD }
        : undefined,
    } as SMTPTransport.Options);
  }
  return transport;
}

type SendEmailDto = {
  sender: Mail.Address;
  receipients: Mail.Address;
  subject: string;
  message: string;
};

/** Validate before sending; transport is created lazily so importing
 *  this module never requires mail env vars (tests/CI safe). */
export const sendEmail = async (dto: SendEmailDto) => {
  const { sender, receipients, subject, message } = dto;
  if (!sender || !receipients || !subject?.trim() || !message?.trim()) {
    throw new Error("sender, receipients, subject and message are required");
  }
  return getTransport().sendMail({
    from: sender,
    to: receipients,
    subject,
    html: message,
    text: message,
  });
};
