import { LiveDataBoundary } from "@/components/dashboard/LiveDataBoundary";
import { Sidebar } from "@/components/dashboard/Sidebar";
import { Topbar } from "@/components/dashboard/Topbar";
import { ProjectProvider } from "@/hooks/useProject";

export default function DashboardLayout({ children }: { children: React.ReactNode }) {
  return (
    <ProjectProvider>
      <LiveDataBoundary>
        <div className="flex h-screen">
          <Sidebar />
          <div className="flex flex-1 flex-col overflow-hidden">
            <Topbar />
            <main className="flex-1 overflow-y-auto p-6">{children}</main>
          </div>
        </div>
      </LiveDataBoundary>
    </ProjectProvider>
  );
}
