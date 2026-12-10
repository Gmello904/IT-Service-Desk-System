// The API returns naive UTC timestamps; mark them as UTC before parsing.
export const parseDate = (s) => (s ? new Date(/[zZ]|[+-]\d\d:?\d\d$/.test(s) ? s : `${s}Z`) : null);

export const fmtDate = (s) =>
  s
    ? parseDate(s).toLocaleString(undefined, { day: "2-digit", month: "short", hour: "2-digit", minute: "2-digit" })
    : "—";

export function timeLeft(due, done) {
  const d = parseDate(due);
  const ref = done ? parseDate(done) : new Date();
  const mins = Math.round((d - ref) / 60000);
  const abs = Math.abs(mins);
  const text = abs >= 1440 ? `${Math.floor(abs / 1440)}d ${Math.floor((abs % 1440) / 60)}h` : abs >= 60 ? `${Math.floor(abs / 60)}h ${abs % 60}m` : `${abs}m`;
  return { late: mins < 0, text: mins < 0 ? `${text} overdue` : `${text} left` };
}

export const Badge = ({ kind, children }) => <span className={`badge badge-${kind}`}>{children}</span>;
export const StatusBadge = ({ value }) => <Badge kind={value}>{value}</Badge>;
export const PriorityBadge = ({ value }) => <Badge kind={`p-${value}`}>{value}</Badge>;

export const CATEGORIES = ["General", "Hardware", "Software", "Network", "Access & Accounts", "Email", "Printing", "Other"];
