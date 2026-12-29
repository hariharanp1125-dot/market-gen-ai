import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { ArrowRight, Plus } from 'lucide-react';
import { PageHeader } from '@/components/layout';
import {
  Button,
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from '@/components/ui';
import { marketmindApi } from '@/services/api';
import type { BusinessAnalysisResponse } from '@/types';
import { BusinessAnalysisPanel } from './BusinessAnalysisPanel';

const ANALYSIS_STORAGE_KEY = 'marketmind:campaign_brief_analysis_v1';

function readCachedAnalysis(): BusinessAnalysisResponse | null {
  try {
    const raw = window.localStorage.getItem(ANALYSIS_STORAGE_KEY);
    return raw ? (JSON.parse(raw) as BusinessAnalysisResponse) : null;
  } catch {
    return null;
  }
}

export function BusinessAnalysisPage() {
  const cached = readCachedAnalysis();
  const [analysis, setAnalysis] = useState<BusinessAnalysisResponse | null>(cached);
  const [isLoading, setIsLoading] = useState(cached === null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const controller = new AbortController();
    async function loadLatest() {
      try {
        const latest = await marketmindApi.getLatestAnalysis(controller.signal);
        if (!controller.signal.aborted && latest) {
          setAnalysis(latest);
          try {
            window.localStorage.setItem(ANALYSIS_STORAGE_KEY, JSON.stringify(latest));
          } catch {
            // Ignore storage quota errors
          }
        }
      } catch (err) {
        if (!controller.signal.aborted && !cached) {
          setError(
            err instanceof Error
              ? err.message
              : 'Unable to load saved Business Analysis from the backend.',
          );
        }
      } finally {
        if (!controller.signal.aborted) {
          setIsLoading(false);
        }
      }
    }
    void loadLatest();
    return () => controller.abort();
  }, [cached]);

  return (
    <div className="flex flex-col gap-6">
      <PageHeader
        title="Business Analysis"
        description="Structured assessment of your business overview, audience fit, market baseline, budget allocation, goal feasibility, risks, and AI recommendations."
        actions={
          <div className="flex flex-wrap items-center gap-2">
            <Link to="/workspace">
              <Button variant="secondary" size="sm" leftIcon={<Plus className="h-3.5 w-3.5" />}>
                Edit Campaign Brief
              </Button>
            </Link>
            <Link to="/analytics">
              <Button
                variant="primary"
                size="sm"
                rightIcon={<ArrowRight className="h-3.5 w-3.5" />}
              >
                Open Analytics
              </Button>
            </Link>
          </div>
        }
      />

      {!isLoading && !analysis && !error ? (
        <Card>
          <CardHeader>
            <CardTitle>No Business Analysis generated yet</CardTitle>
            <CardDescription>
              Submit a Campaign Brief to automatically generate and persist your 8-section Business
              Analysis in SQLite.
            </CardDescription>
          </CardHeader>
          <CardContent className="pt-2">
            <Link to="/workspace">
              <Button variant="primary" size="sm" leftIcon={<Plus className="h-4 w-4" />}>
                Create Campaign Brief
              </Button>
            </Link>
          </CardContent>
        </Card>
      ) : (
        <BusinessAnalysisPanel analysis={analysis} isLoading={isLoading} error={error} />
      )}
    </div>
  );
}
