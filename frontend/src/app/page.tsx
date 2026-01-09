import Link from "next/link";
import { Button } from "@/components/ui/button";

export default function Home() {
  return (
    <div className="min-h-screen flex flex-col items-center justify-center bg-gradient-to-b from-blue-50 to-white">
      <div className="max-w-4xl mx-auto text-center px-4">
        <h1 className="text-5xl font-bold text-gray-900 mb-6">
          ShopAssist Autopilot
        </h1>
        <p className="text-xl text-gray-600 mb-8">
          AI-powered customer support automation for your e-commerce store.
          Handle support tickets, answer questions, and process returns - all
          with full transparency and human oversight.
        </p>
        <div className="flex gap-4 justify-center">
          <Link href="/login">
            <Button size="lg">Sign In</Button>
          </Link>
          <Link href="/register">
            <Button size="lg" variant="outline">
              Get Started
            </Button>
          </Link>
        </div>
      </div>

      <div className="mt-16 grid grid-cols-1 md:grid-cols-3 gap-8 max-w-5xl mx-auto px-4">
        <FeatureCard
          title="AI-Powered Responses"
          description="Grounded answers based on your store policies and FAQs, never hallucinations."
        />
        <FeatureCard
          title="Full Transparency"
          description="See exactly why the AI answered the way it did, with citations and tool logs."
        />
        <FeatureCard
          title="Human in the Loop"
          description="Review and approve AI responses, or enable safe auto-send with guardrails."
        />
      </div>
    </div>
  );
}

function FeatureCard({
  title,
  description,
}: {
  title: string;
  description: string;
}) {
  return (
    <div className="bg-white p-6 rounded-lg shadow-md border">
      <h3 className="text-lg font-semibold text-gray-900 mb-2">{title}</h3>
      <p className="text-gray-600">{description}</p>
    </div>
  );
}
