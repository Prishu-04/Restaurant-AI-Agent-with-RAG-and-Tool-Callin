export default function StaffLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <main className="staff-placeholder">
      <div className="staff-placeholder-inner">{children}</div>
    </main>
  );
}
