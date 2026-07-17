export interface RunMeta {
  source_label: string;
  generated_at: string;
  period_start: string | null;
  period_end: string | null;
  total_orders_analyzed: number;
  total_customers_analyzed: number;
  data_notes: string[];
}

export interface MonthlyPoint {
  period: string;
  revenue: number;
  orders: number;
  growth_rate: number | null;
  is_partial: boolean;
}

export interface TrendSummary {
  latest_period: string | null;
  latest_revenue: number;
  latest_growth_rate: number | null;
  total_revenue: number;
  period_count: number;
  latest_period_is_partial: boolean;
  partial_period_label: string | null;
}

export interface RevenueTrend {
  monthly: MonthlyPoint[];
  weekly: MonthlyPoint[];
  summary: TrendSummary;
}

export interface CategoryRevenue {
  category: string;
  revenue: number;
}

export interface Kpis {
  average_order_value: number;
  total_revenue: number;
  total_orders: number;
  total_customers: number;
  repeat_customers: number;
  repeat_purchase_rate: number;
  top_category: string | null;
  top_category_revenue: number;
  revenue_by_category: CategoryRevenue[];
}

export interface ProductRow {
  product_id: string;
  category: string;
  revenue: number;
  units_sold: number;
}

export interface CategoryBreakdown {
  category: string;
  revenue: number;
  revenue_share: number;
  units_sold: number;
  distinct_products: number;
}

export interface TrendingProduct {
  product_id: string;
  category: string;
  recent_units: number;
  prior_units: number;
  pct_change: number;
}

export interface VelocityProduct {
  product_id: string;
  category: string;
  velocity_per_30d: number;
}

export interface ProductPerformance {
  top_products: ProductRow[];
  bottom_products: ProductRow[];
  categories: CategoryBreakdown[];
  trending: {
    trending_up: TrendingProduct[];
    trending_down: TrendingProduct[];
  };
  velocity: {
    fast_moving: VelocityProduct[];
    slow_moving: VelocityProduct[];
  };
}

export interface SegmentSummary {
  segment: string;
  customers: number;
  share: number;
  total_monetary: number;
  avg_monetary: number;
}

export interface AnalysisPayload {
  meta: RunMeta;
  revenue_trend: RevenueTrend;
  kpis: Kpis;
  product_performance: ProductPerformance;
  customer_segments: SegmentSummary[];
  executive_summary: string;
  recommendations: string[];
}

export const REQUIRED_UPLOAD_KEYS = [
  "orders",
  "order_items",
  "order_payments",
  "products",
  "customers",
] as const;

export type UploadKey = (typeof REQUIRED_UPLOAD_KEYS)[number] | "category_translation";

// Mirrors the tolerant filename matching in src/etl/extract.py, kept in
// sync manually — this copy is for client-side labeling/preview only;
// the backend's matching is authoritative.
export const UPLOAD_ALIASES: Record<UploadKey, string[]> = {
  orders: ["olist_orders_dataset", "orders"],
  order_items: ["olist_order_items_dataset", "order_items"],
  order_payments: ["olist_order_payments_dataset", "order_payments"],
  products: ["olist_products_dataset", "products"],
  customers: ["olist_customers_dataset", "customers"],
  category_translation: ["product_category_name_translation", "category_translation"],
};

export function matchUploadKey(filename: string): UploadKey | null {
  const lowered = filename.toLowerCase();
  for (const key of Object.keys(UPLOAD_ALIASES) as UploadKey[]) {
    if (UPLOAD_ALIASES[key].some((alias) => lowered.includes(alias))) {
      return key;
    }
  }
  return null;
}
