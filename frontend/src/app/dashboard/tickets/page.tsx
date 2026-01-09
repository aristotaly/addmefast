"use client";

import { useEffect, useState } from "react";
import { useSearchParams } from "next/navigation";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { api } from "@/lib/api";

interface Ticket {
  id: string;
  channel: string;
  status: string;
  subject: string | null;
  created_at: string;
  customer?: {
    email: string;
    name: string | null;
  } | null;
}

const statusColors: Record<string, string> = {
  open: "bg-yellow-100 text-yellow-800",
  pending_customer: "bg-blue-100 text-blue-800",
  pending_agent: "bg-purple-100 text-purple-800",
  resolved: "bg-green-100 text-green-800",
  escalated: "bg-red-100 text-red-800",
};

export default function TicketsPage() {
  const searchParams = useSearchParams();
  const storeId = searchParams.get("store");
  
  const [tickets, setTickets] = useState<Ticket[]>([]);
  const [loading, setLoading] = useState(true);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [statusFilter, setStatusFilter] = useState<string | undefined>();

  useEffect(() => {
    if (storeId) {
      loadTickets();
    }
  }, [storeId, page, statusFilter]);

  const loadTickets = async () => {
    if (!storeId) return;
    
    setLoading(true);
    try {
      const data = await api.listTickets(storeId, { page, status: statusFilter });
      setTickets(data.items);
      setTotal(data.total);
    } catch (error) {
      console.error("Failed to load tickets:", error);
    } finally {
      setLoading(false);
    }
  };

  if (!storeId) {
    return (
      <Card>
        <CardContent className="py-12 text-center">
          <p className="text-gray-500">Please select a store from the dashboard.</p>
        </CardContent>
      </Card>
    );
  }

  return (
    <div>
      <div className="flex justify-between items-center mb-6">
        <h1 className="text-2xl font-bold text-gray-900">Tickets</h1>
        <div className="flex gap-2">
          <select
            className="px-3 py-2 border rounded-md text-sm"
            value={statusFilter || ""}
            onChange={(e) => setStatusFilter(e.target.value || undefined)}
          >
            <option value="">All Statuses</option>
            <option value="open">Open</option>
            <option value="pending_customer">Pending Customer</option>
            <option value="pending_agent">Pending Agent</option>
            <option value="escalated">Escalated</option>
            <option value="resolved">Resolved</option>
          </select>
        </div>
      </div>

      {loading ? (
        <div className="flex items-center justify-center h-64">
          <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600"></div>
        </div>
      ) : tickets.length === 0 ? (
        <Card>
          <CardContent className="py-12 text-center">
            <p className="text-gray-500">No tickets found.</p>
          </CardContent>
        </Card>
      ) : (
        <div className="space-y-4">
          {tickets.map((ticket) => (
            <Card key={ticket.id} className="hover:shadow-md transition-shadow cursor-pointer">
              <CardContent className="py-4">
                <div className="flex items-center justify-between">
                  <div className="flex-1">
                    <div className="flex items-center gap-3">
                      <span className={`px-2 py-1 rounded-full text-xs font-medium ${statusColors[ticket.status] || "bg-gray-100"}`}>
                        {ticket.status.replace("_", " ")}
                      </span>
                      <span className="text-xs text-gray-500 uppercase">
                        {ticket.channel}
                      </span>
                    </div>
                    <h3 className="mt-2 text-lg font-medium text-gray-900">
                      {ticket.subject || "No subject"}
                    </h3>
                    <p className="text-sm text-gray-500">
                      {ticket.customer?.email || "Unknown customer"} •{" "}
                      {new Date(ticket.created_at).toLocaleDateString()}
                    </p>
                  </div>
                  <Button variant="outline" size="sm">
                    View
                  </Button>
                </div>
              </CardContent>
            </Card>
          ))}

          {/* Pagination */}
          <div className="flex justify-between items-center pt-4">
            <p className="text-sm text-gray-500">
              Showing {tickets.length} of {total} tickets
            </p>
            <div className="flex gap-2">
              <Button
                variant="outline"
                size="sm"
                onClick={() => setPage(p => Math.max(1, p - 1))}
                disabled={page === 1}
              >
                Previous
              </Button>
              <Button
                variant="outline"
                size="sm"
                onClick={() => setPage(p => p + 1)}
                disabled={tickets.length < 20}
              >
                Next
              </Button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
