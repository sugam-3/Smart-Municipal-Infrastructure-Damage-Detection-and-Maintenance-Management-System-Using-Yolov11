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
  /** What this person may do next: start, complete, add_photo, assign, reassign, edit, cancel. */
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
