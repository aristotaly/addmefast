"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { api } from "@/lib/api";

interface Store {
  id: string;
  name: string;
  domain: string | null;
  store_key: string;
}

export default function DashboardPage() {
  const [stores, setStores] = useState<Store[]>([]);
  const [loading, setLoading] = useState(true);
  const [showCreateForm, setShowCreateForm] = useState(false);
  const [newStoreName, setNewStoreName] = useState("");
  const [creating, setCreating] = useState(false);

  useEffect(() => {
    loadStores();
  }, []);

  const loadStores = async () => {
    try {
      const data = await api.listStores();
      setStores(data);
    } catch (error) {
      console.error("Failed to load stores:", error);
    } finally {
      setLoading(false);
    }
  };

  const handleCreateStore = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newStoreName.trim()) return;

    setCreating(true);
    try {
      await api.createStore(newStoreName);
      setNewStoreName("");
      setShowCreateForm(false);
      loadStores();
    } catch (error) {
      console.error("Failed to create store:", error);
    } finally {
      setCreating(false);
    }
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600"></div>
      </div>
    );
  }

  return (
    <div>
      <div className="flex justify-between items-center mb-6">
        <h1 className="text-2xl font-bold text-gray-900">Dashboard</h1>
        <Button onClick={() => setShowCreateForm(true)}>
          Create Store
        </Button>
      </div>

      {showCreateForm && (
        <Card className="mb-6">
          <CardHeader>
            <CardTitle>Create New Store</CardTitle>
          </CardHeader>
          <CardContent>
            <form onSubmit={handleCreateStore} className="flex gap-4">
              <input
                type="text"
                placeholder="Store name"
                value={newStoreName}
                onChange={(e) => setNewStoreName(e.target.value)}
                className="flex-1 px-3 py-2 border rounded-md"
                required
              />
              <Button type="submit" disabled={creating}>
                {creating ? "Creating..." : "Create"}
              </Button>
              <Button
                type="button"
                variant="outline"
                onClick={() => setShowCreateForm(false)}
              >
                Cancel
              </Button>
            </form>
          </CardContent>
        </Card>
      )}

      {stores.length === 0 ? (
        <Card>
          <CardContent className="py-12 text-center">
            <h2 className="text-xl font-semibold text-gray-700 mb-2">
              No stores yet
            </h2>
            <p className="text-gray-500 mb-4">
              Create your first store to get started with ShopAssist Autopilot.
            </p>
            <Button onClick={() => setShowCreateForm(true)}>
              Create Your First Store
            </Button>
          </CardContent>
        </Card>
      ) : (
        <div className="grid gap-6 md:grid-cols-2 lg:grid-cols-3">
          {stores.map((store) => (
            <Card key={store.id} className="hover:shadow-md transition-shadow">
              <CardHeader>
                <CardTitle>{store.name}</CardTitle>
                <CardDescription>
                  {store.domain || "No domain configured"}
                </CardDescription>
              </CardHeader>
              <CardContent>
                <div className="space-y-4">
                  <div className="text-sm text-gray-500">
                    <span className="font-medium">Store Key:</span>
                    <code className="ml-2 bg-gray-100 px-2 py-1 rounded text-xs">
                      {store.store_key.substring(0, 16)}...
                    </code>
                  </div>
                  <div className="flex gap-2">
                    <Link href={`/dashboard/tickets?store=${store.id}`}>
                      <Button size="sm">View Tickets</Button>
                    </Link>
                    <Link href={`/dashboard/settings?store=${store.id}`}>
                      <Button size="sm" variant="outline">
                        Settings
                      </Button>
                    </Link>
                  </div>
                </div>
              </CardContent>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}
