"use client";

import { useEffect, useState } from "react";
import { useSearchParams } from "next/navigation";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { api } from "@/lib/api";

interface Analytics {
  tickets_today: number;
  tickets_week: number;
  tickets_month: number;
  auto_send_rate: number;
  escalation_rate: number;
  resolution_rate: number;
  intent_distribution: Record<string, number>;
}

export default function AnalyticsPage() {
  const searchParams = useSearchParams();
  const storeId = searchParams.get("store");
  
  const [analytics, setAnalytics] = useState<Analytics | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (storeId) {
      loadAnalytics();
    }
  }, [storeId]);

  const loadAnalytics = async () => {
    if (!storeId) return;
    
    setLoading(true);
    try {
      const data = await api.getAnalytics(storeId);
      setAnalytics(data);
    } catch (error) {
      console.error("Failed to load analytics:", error);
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

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600"></div>
      </div>
    );
  }

  if (!analytics) {
    return (
      <Card>
        <CardContent className="py-12 text-center">
          <p className="text-gray-500">Failed to load analytics.</p>
        </CardContent>
      </Card>
    );
  }

  return (
    <div>
      <h1 className="text-2xl font-bold text-gray-900 mb-6">Analytics</h1>

      {/* Ticket Stats */}
      <div className="grid gap-6 md:grid-cols-3 mb-6">
        <StatCard
          title="Today's Tickets"
          value={analytics.tickets_today}
          description="New tickets today"
        />
        <StatCard
          title="This Week"
          value={analytics.tickets_week}
          description="Tickets this week"
        />
        <StatCard
          title="This Month"
          value={analytics.tickets_month}
          description="Tickets this month"
        />
      </div>

      {/* Performance Stats */}
      <div className="grid gap-6 md:grid-cols-3 mb-6">
        <StatCard
          title="Auto-Send Rate"
          value={`${analytics.auto_send_rate.toFixed(1)}%`}
          description="Responses auto-sent"
        />
        <StatCard
          title="Escalation Rate"
          value={`${analytics.escalation_rate.toFixed(1)}%`}
          description="Escalated to human"
        />
        <StatCard
          title="Resolution Rate"
          value={`${analytics.resolution_rate.toFixed(1)}%`}
          description="Tickets resolved"
        />
      </div>

      {/* Intent Distribution */}
      <Card>
        <CardHeader>
          <CardTitle>Intent Distribution</CardTitle>
        </CardHeader>
        <CardContent>
          {Object.keys(analytics.intent_distribution).length === 0 ? (
            <p className="text-gray-500 text-center py-4">
              No intent data available yet.
            </p>
          ) : (
            <div className="space-y-3">
              {Object.entries(analytics.intent_distribution).map(([intent, count]) => (
                <div key={intent} className="flex items-center">
                  <span className="w-32 text-sm font-medium text-gray-600 capitalize">
                    {intent.replace("_", " ")}
                  </span>
                  <div className="flex-1 mx-4 h-4 bg-gray-100 rounded-full overflow-hidden">
                    <div
                      className="h-full bg-blue-500 rounded-full"
                      style={{
                        width: `${Math.min(100, (count / analytics.tickets_month) * 100)}%`,
                      }}
                    />
                  </div>
                  <span className="text-sm text-gray-500 w-12 text-right">
                    {count}
                  </span>
                </div>
              ))}
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
}

function StatCard({
  title,
  value,
  description,
}: {
  title: string;
  value: string | number;
  description: string;
}) {
  return (
    <Card>
      <CardHeader className="pb-2">
        <p className="text-sm font-medium text-gray-500">{title}</p>
      </CardHeader>
      <CardContent>
        <p className="text-3xl font-bold text-gray-900">{value}</p>
        <p className="text-sm text-gray-500 mt-1">{description}</p>
      </CardContent>
    </Card>
  );
}
