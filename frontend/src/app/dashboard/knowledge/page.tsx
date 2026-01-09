"use client";

import { useEffect, useState } from "react";
import { useSearchParams } from "next/navigation";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { api } from "@/lib/api";

interface KnowledgeDoc {
  id: string;
  source_type: string;
  title: string;
  content: string;
}

export default function KnowledgePage() {
  const searchParams = useSearchParams();
  const storeId = searchParams.get("store");
  
  const [docs, setDocs] = useState<KnowledgeDoc[]>([]);
  const [loading, setLoading] = useState(true);
  const [showEditor, setShowEditor] = useState(false);
  const [editingDoc, setEditingDoc] = useState<KnowledgeDoc | null>(null);
  const [title, setTitle] = useState("");
  const [content, setContent] = useState("");
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    if (storeId) {
      loadDocs();
    }
  }, [storeId]);

  const loadDocs = async () => {
    if (!storeId) return;
    
    setLoading(true);
    try {
      const data = await api.listKnowledgeDocs(storeId);
      setDocs(data);
    } catch (error) {
      console.error("Failed to load documents:", error);
    } finally {
      setLoading(false);
    }
  };

  const handleCreate = () => {
    setEditingDoc(null);
    setTitle("");
    setContent("");
    setShowEditor(true);
  };

  const handleEdit = (doc: KnowledgeDoc) => {
    setEditingDoc(doc);
    setTitle(doc.title);
    setContent(doc.content);
    setShowEditor(true);
  };

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!storeId || !title.trim() || !content.trim()) return;

    setSaving(true);
    try {
      await api.createKnowledgeDoc(storeId, {
        title,
        content,
        source_type: "faq",
      });
      setShowEditor(false);
      loadDocs();
    } catch (error) {
      console.error("Failed to save document:", error);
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

  return (
    <div>
      <div className="flex justify-between items-center mb-6">
        <h1 className="text-2xl font-bold text-gray-900">Knowledge Base</h1>
        <Button onClick={handleCreate}>Add Document</Button>
      </div>

      {showEditor && (
        <Card className="mb-6">
          <CardHeader>
            <CardTitle>
              {editingDoc ? "Edit Document" : "New Document"}
            </CardTitle>
          </CardHeader>
          <CardContent>
            <form onSubmit={handleSave} className="space-y-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">
                  Title
                </label>
                <input
                  type="text"
                  placeholder="Document title"
                  value={title}
                  onChange={(e) => setTitle(e.target.value)}
                  className="w-full px-3 py-2 border rounded-md"
                  required
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">
                  Content (Markdown)
                </label>
                <textarea
                  placeholder="Document content in Markdown format..."
                  value={content}
                  onChange={(e) => setContent(e.target.value)}
                  className="w-full px-3 py-2 border rounded-md h-64 font-mono text-sm"
                  required
                />
              </div>
              <div className="flex gap-2">
                <Button type="submit" disabled={saving}>
                  {saving ? "Saving..." : "Save"}
                </Button>
                <Button
                  type="button"
                  variant="outline"
                  onClick={() => setShowEditor(false)}
                >
                  Cancel
                </Button>
              </div>
            </form>
          </CardContent>
        </Card>
      )}

      {loading ? (
        <div className="flex items-center justify-center h-64">
          <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600"></div>
        </div>
      ) : docs.length === 0 ? (
        <Card>
          <CardContent className="py-12 text-center">
            <h2 className="text-xl font-semibold text-gray-700 mb-2">
              No documents yet
            </h2>
            <p className="text-gray-500 mb-4">
              Add FAQs, policies, and product information to power your AI assistant.
            </p>
            <Button onClick={handleCreate}>Add Your First Document</Button>
          </CardContent>
        </Card>
      ) : (
        <div className="grid gap-4 md:grid-cols-2">
          {docs.map((doc) => (
            <Card key={doc.id} className="hover:shadow-md transition-shadow">
              <CardHeader>
                <div className="flex justify-between items-start">
                  <div>
                    <span className="text-xs uppercase text-gray-500 font-medium">
                      {doc.source_type}
                    </span>
                    <CardTitle className="mt-1">{doc.title}</CardTitle>
                  </div>
                  <Button
                    variant="outline"
                    size="sm"
                    onClick={() => handleEdit(doc)}
                  >
                    Edit
                  </Button>
                </div>
              </CardHeader>
              <CardContent>
                <p className="text-sm text-gray-600 line-clamp-3">
                  {doc.content.substring(0, 200)}...
                </p>
              </CardContent>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}
