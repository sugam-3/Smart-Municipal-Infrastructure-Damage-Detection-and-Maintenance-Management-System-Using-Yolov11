export type Role = 'engineer' | 'officer' | 'admin';

export type User = {
  id: number;
  full_name: string;
  email: string;
  phone: string | null;
  /** Empty until an administrator approves the account. */
  role: Role | null;
  account_status: 'pending' | 'active' | 'disabled';
  created_at: string;
};

export type Person = { id: number; full_name: string };

export type InspectionImage = {
  id: number;
  kind: 'inspection' | 'post_repair';
  width: number;
  height: number;
  /** Needs the sign-in token, like every other request. */
  url: string;
};

/** The scale marked on the photo: two points a known real distance apart. */
export type Calibration = {
  /** Pixels of the stored photo, origin at the top left. */
  x1: number;
  y1: number;
  x2: number;
  y2: number;
  length_mm: number;
  length_px: number;
  mm_per_px: number;
  set_by: Person | null;
  set_at: string;
};

/** Roads and places near the damage, from OpenStreetMap. */
export type SurroundingsContext = {
  source: string;
  road_radius_m: number;
  place_radius_m: number;
  road: { class: string; name: string | null } | null;
  places: { kind: string; name: string | null; distance_m: number }[];
  fetched_at: string;
};

/** The engineer's saved summary. */
export type SavedSummary = {
  text: string;
  /** True when the starting draft came from Gemini (an outside AI service). */
  ai_assisted: boolean;
  by: Person | null;
  at: string;
};

export type SummaryDraft = { text: string; source: 'template' | 'gemini'; note: string | null };

/** Score from the rules engine, with the points behind it. */
export type Priority = {
  score: number;
  level: 'low' | 'normal' | 'high' | 'urgent';
  /** 'mm' when severity was judged on real size, otherwise the share of the photo. */
  basis: 'mm' | 'photo_share';
  bands_status: string;
  has_context: boolean;
  factors: { name: string; points: number; note: string }[];
};

export type Inspection = {
  id: number;
  reference_code: string;
  category: 'road' | 'building' | 'bridge';
  status: 'submitted' | 'processing' | 'completed' | 'failed' | 'reviewed';
  detection_status: 'pending' | 'damage_found' | 'no_damage' | 'failed';
  overall_severity: 'Low' | 'Medium' | 'High' | 'Critical' | null;
  latitude: number;
  longitude: number;
  ward_no: number | null;
  address: string | null;
  engineer: Person;
  captured_at: string;
  created_at: string;
  description: string | null;
  location_source: 'gps' | 'manual';
  gps_accuracy_m: number | null;
  review_outcome: 'maintenance_required' | 'no_action' | null;
  review_remarks: string | null;
  reviewer: Person | null;
  reviewed_at: string | null;
  images: InspectionImage[];
  calibration: Calibration | null;
  priority: Priority | null;
  context: SurroundingsContext | null;
  /** False when the lookup is switched off on the server. */
  context_available: boolean;
  summary: SavedSummary | null;
  /** False when Gemini is not set up on the server; drafts then come from a template. */
  llm_available: boolean;
  tasks: { id: number; reference_code: string; status: string; priority: string }[];
  can_edit: boolean;
  can_review: boolean;
};

export type Detection = {
  id: number;
  class_name: string;
  confidence: number;
  /** Pixels of the stored photo, origin at the top left. */
  bbox: { x1: number; y1: number; x2: number; y2: number };
  severity: 'Low' | 'Medium' | 'High' | 'Critical';
  /** What the rules gave, before any change by an engineer. */
  system_severity: 'Low' | 'Medium' | 'High' | 'Critical';
  severity_source: 'rule' | 'engineer';
  /** Width and height of the box in millimetres; null until a scale is set on the photo. */
  size_mm: { width_mm: number; height_mm: number } | null;
  /** Outline from a segmentation model; null for a box-only detector. */
  polygon: [number, number][] | null;
  /** Area of the outline in square millimetres, when there is an outline and a scale. */
  area_mm2: number | null;
};

export type DetectionResult = {
  status: 'completed' | 'failed';
  error: string | null;
  provider: string;
  is_simulated: boolean;
  model: { name: string; version: string };
  image: { id: number; width: number; height: number };
  detections: Detection[];
};

/** One row of an inspection list. The full record has more (see Inspection). */
export type InspectionSummary = Pick<
  Inspection,
  | 'id'
  | 'reference_code'
  | 'category'
  | 'status'
  | 'detection_status'
  | 'overall_severity'
  | 'latitude'
  | 'longitude'
  | 'ward_no'
  | 'address'
  | 'engineer'
  | 'captured_at'
  | 'created_at'
>;

export type PageMeta = { page: number; per_page: number; total: number; pages: number };

export type EngineerDashboard = {
  stats: {
    inspections_this_month: number;
    my_inspections_this_month: number;
    awaiting_review: number;
    serious_awaiting_review: number;
    tasks_pending_assignment: number;
    tasks_overdue: number;
  };
  review_queue: InspectionSummary[];
  recent: InspectionSummary[];
};

/** One marker from /locations. */
export type MapLocation = {
  id: number;
  reference_code: string;
  latitude: number;
  longitude: number;
  category: Inspection['category'];
  status: Inspection['status'];
  overall_severity: Inspection['overall_severity'];
  ward_no: number | null;
  address: string | null;
  captured_at: string;
  task: { id: number; reference_code: string; status: string } | null;
};

export type TaskStatus = 'pending' | 'assigned' | 'in_progress' | 'completed' | 'cancelled';
export type TaskPriority = 'low' | 'normal' | 'high' | 'urgent';

/** One row of a task list. */
export type TaskSummary = {
  id: number;
  reference_code: string;
  status: TaskStatus;
  priority: TaskPriority;
  /** YYYY-MM-DD */
  due_date: string | null;
  inspection: {
    id: number;
    reference_code: string;
    category: Inspection['category'];
    overall_severity: Inspection['overall_severity'];
    address: string | null;
    ward_no: number | null;
    latitude: number;
    longitude: number;
  };
  officer: Person | null;
  created_at: string;
  /** Set once the task is completed: verified, flagged (a check failed) or needs_review. */
  verification_outcome: 'verified' | 'flagged' | 'needs_review' | null;
};

/** One of the checks made on a finished repair. */
export type RepairCheck = {
  key: string;
  label: string;
  status: 'passed' | 'failed' | 'unknown' | 'not_available';
  detail: string;
};

export type TaskDetail = TaskSummary & {
  instructions: string | null;
  repair_remarks: string | null;
  completed_at: string | null;
  approved_at: string | null;
  creator: Person;
  approver: Person | null;
  history: { from_status: string | null; to_status: string; note: string | null; user: Person; created_at: string }[];
  images: InspectionImage[];
  verification: { outcome: NonNullable<TaskSummary['verification_outcome']>; checks: RepairCheck[]; verified_at: string } | null;
  /** What this person may do next: start, complete, add_photo, assign, reassign, edit, cancel, verify. */
  allowed_actions: string[];
};

export type Officer = { id: number; full_name: string; phone: string | null; open_tasks: number };

export type MaintenanceDashboard = {
  stats: { assigned: number; in_progress: number; completed_this_month: number; overdue: number };
};

export type AuditEntry = {
  id: number;
  actor: Person | null;
  action: string;
  entity_type: string;
  entity_id: number | null;
  details: Record<string, unknown> | null;
  created_at: string;
};

export type AdminDashboard = {
  users: { active_by_role: Record<Role, number>; pending_approval: number; disabled: number };
  inspections: {
    total: number;
    by_category: Record<string, number>;
    by_severity: Record<string, number>;
    by_status: Record<string, number>;
    no_ward: number;
  };
  wards: { ward_no: number; inspections: number; serious: number }[];
  tasks: { by_status: Record<string, number>; overdue: number };
  reports: { inspections_with_reports: number };
  trend: { month: string; inspections: number; tasks_completed: number }[];
  recent_activity: AuditEntry[];
  system: { detection_provider: string; detection_is_simulated: boolean };
};

export type ReportSummary = {
  id: number;
  reference_code: string;
  inspection_id: number;
  inspection_code: string;
  version: number;
  created_at: string;
  generated_by: Person | null;
  category: Inspection['category'];
  overall_severity: Inspection['overall_severity'];
  is_simulated: boolean;
};

/** The saved content of one report version. It never changes after it is made. */
export type ReportDetail = ReportSummary & {
  snapshot: {
    inspection_code: string;
    category: Inspection['category'];
    description: string | null;
    location: {
      latitude: number;
      longitude: number;
      source: 'gps' | 'manual';
      accuracy_m: number | null;
      ward_no: number | null;
      address: string | null;
    };
    captured_at: string;
    engineer: Person | null;
    status: string;
    overall_severity: Inspection['overall_severity'];
    detection: {
      status: string;
      provider: string;
      is_simulated: boolean;
      model: { name: string; version: string };
      detections: {
        id: number;
        class_name: string;
        confidence: number;
        severity: string;
        system_severity: string;
        severity_source: string;
        changes: { old_severity: string; new_severity: string; reason: string; by: Person | null; at: string }[];
      }[];
    } | null;
    review: {
      outcome: 'maintenance_required' | 'no_action';
      remarks: string | null;
      reviewer: Person | null;
      reviewed_at: string | null;
    } | null;
    generated_at: string;
  };
};

/** An inspection already recorded close to a point (GET /inspections/nearby). */
export type NearbyInspection = {
  id: number;
  reference_code: string;
  category: 'road' | 'building' | 'bridge';
  status: Inspection['status'];
  overall_severity: Inspection['overall_severity'];
  address: string | null;
  created_at: string;
  distance_m: number;
};
