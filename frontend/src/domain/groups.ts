/** Presentation names for the two fixed question categories. */

import type { GroupName } from "../api/types";

const LABELS: Record<GroupName, string> = {
  behavioral: "Behavioral",
  system_design: "System design",
};

const GROUP_NAMES: readonly GroupName[] = ["behavioral", "system_design"];

export function groupLabel(name: GroupName): string {
  return LABELS[name];
}

/** Narrows a URL path segment, which is a string until proven otherwise. */
export function parseGroupName(value: string | undefined): GroupName | null {
  return GROUP_NAMES.includes(value as GroupName) ? (value as GroupName) : null;
}
