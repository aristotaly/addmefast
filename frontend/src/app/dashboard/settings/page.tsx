"use client";

import { useEffect, useState } from "react";
import { useSearchParams } from "next/navigation";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { api } from "@/lib/api";

export default function SettingsPage() {
  const searchParams = useSearchParams();
  const storeId = searchParams.get("store");
  
  const [store, setStore] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  
  // Settings state
  const [autoSendEnabled, setAutoSendEnabled] = useState(false);
  const [minConfidence, setMinConfidence] = useState(0.8);
  const [refundSensitive, setRefundSensitive] = useState(true);

  useEffect(() => {
    if (storeId) {
      loadStore();
    }
  }, [storeId]);

  const loadStore = async () => {
    if (!storeId) return;
    
    setLoading(true);
    try {
      const data = await api.getStore(storeId);
      setStore(data);
      
      // Set settings from store
      const settings = data.settings_json || {};
      setAutoSendEnabled(settings.auto_send_enabled || false);
      setMinConfidence(settings.min_confidence_autosend || 0.8);
      setRefundSensitive(settings.refund_sensitive_mode ?? true);
    } catch (error) {
      console.error("Failed to load store:", error);
    } finally {
      setLoading(false);
    }
  };

  const handleSaveSettings = async () => {
    if (!storeId) return;
    
    setSaving(true);
    try {
      // This would call the settings update API
      console.log("Saving settings:", {
        auto_send_enabled: autoSendEnabled,
        min_confidence_autosend: minConfidence,
        refund_sensitive_mode: refundSensitive,
      });
      // await api.updateStoreSettings(storeId, settings);
    } catch (error) {
      console.error("Failed to save settings:", error);
    } finally {
      setSaving(false);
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

  return (
    <div className="max-w-2xl">
      <h1 className="text-2xl font-bold text-gray-900 mb-6">Settings</h1>

      {/* Store Info */}
      <Card className="mb-6">
        <CardHeader>
          <CardTitle>Store Information</CardTitle>
        </CardHeader>
        <CardContent className="space-y-4">
          <div>
            <label className="text-sm font-medium text-gray-700">Store Name</label>
            <p className="mt-1 text-gray-900">{store?.name}</p>
          </div>
          <div>
            <label className="text-sm font-medium text-gray-700">Store Key</label>
            <code className="mt-1 block bg-gray-100 p-2 rounded text-sm">
              {store?.store_key}
            </code>
            <p className="text-xs text-gray-500 mt-1">
              Use this key in your widget embed code
            </p>
          </div>
        </CardContent>
      </Card>

      {/* Widget Embed */}
      <Card className="mb-6">
        <CardHeader>
          <CardTitle>Widget Embed Code</CardTitle>
          <CardDescription>
            Add this script to your store to enable the chat widget
          </CardDescription>
        </CardHeader>
        <CardContent>
          <pre className="bg-gray-900 text-green-400 p-4 rounded-lg overflow-x-auto text-sm">
{`<script
  src="https://app.shopassist.ai/widget.js"
  data-store="${store?.store_key}"
></script>`}
          </pre>
          <Button
            variant="outline"
            size="sm"
            className="mt-3"
            onClick={() => {
              navigator.clipboard.writeText(
                `<script src="https://app.shopassist.ai/widget.js" data-store="${store?.store_key}"></script>`
              );
            }}
          >
            Copy Code
          </Button>
        </CardContent>
      </Card>

      {/* Automation Settings */}
      <Card className="mb-6">
        <CardHeader>
          <CardTitle>Automation Settings</CardTitle>
          <CardDescription>
            Configure how the AI assistant handles responses
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-6">
          <div className="flex items-center justify-between">
            <div>
              <label className="text-sm font-medium text-gray-900">
                Auto-Send Responses
              </label>
              <p className="text-sm text-gray-500">
                Automatically send AI responses that pass safety checks
              </p>
            </div>
            <button
              onClick={() => setAutoSendEnabled(!autoSendEnabled)}
              className={`relative inline-flex h-6 w-11 items-center rounded-full transition-colors ${
                autoSendEnabled ? "bg-blue-600" : "bg-gray-200"
              }`}
            >
              <span
                className={`inline-block h-4 w-4 transform rounded-full bg-white transition-transform ${
                  autoSendEnabled ? "translate-x-6" : "translate-x-1"
                }`}
              />
            </button>
          </div>

          <div>
            <label className="text-sm font-medium text-gray-900">
              Minimum Confidence for Auto-Send
            </label>
            <p className="text-sm text-gray-500 mb-2">
              Only auto-send when confidence is above this threshold
            </p>
            <div className="flex items-center gap-4">
              <input
                type="range"
                min="0.5"
                max="1"
                step="0.05"
                value={minConfidence}
                onChange={(e) => setMinConfidence(parseFloat(e.target.value))}
                className="flex-1"
              />
              <span className="text-sm font-medium w-16">
                {(minConfidence * 100).toFixed(0)}%
              </span>
            </div>
          </div>

          <div className="flex items-center justify-between">
            <div>
              <label className="text-sm font-medium text-gray-900">
                Refund Sensitive Mode
              </label>
              <p className="text-sm text-gray-500">
                Always require human review for refund-related requests
              </p>
            </div>
            <button
              onClick={() => setRefundSensitive(!refundSensitive)}
              className={`relative inline-flex h-6 w-11 items-center rounded-full transition-colors ${
                refundSensitive ? "bg-blue-600" : "bg-gray-200"
              }`}
            >
              <span
                className={`inline-block h-4 w-4 transform rounded-full bg-white transition-transform ${
                  refundSensitive ? "translate-x-6" : "translate-x-1"
                }`}
              />
            </button>
          </div>

          <Button onClick={handleSaveSettings} disabled={saving}>
            {saving ? "Saving..." : "Save Settings"}
          </Button>
        </CardContent>
      </Card>
    </div>
  );
}
