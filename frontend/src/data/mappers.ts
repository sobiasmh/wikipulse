import type {
  Edit,
  Flag,
  PageCount,
  PulseStats,
  PulseUpdate,
  StreamStatus,
  Summary,
  Verdict,
} from '../domain/models'
import type {
  EditDto,
  FlagDto,
  MessageDto,
  PageCountDto,
  StatsDto,
  StatusDto,
  SummaryDto,
} from './dto'

/** Turn a raw message into an update, or null if it is broken or of a type we do not know. */
export function parseUpdate(text: string): PulseUpdate | null {
  let value: unknown
  try {
    value = JSON.parse(text)
  } catch {
    return null
  }
  return isMessageDto(value) ? toUpdate(value) : null
}

// --- Backend format (snake_case) to domain models (camelCase) ---

function toUpdate(dto: MessageDto): PulseUpdate {
  switch (dto.type) {
    case 'snapshot':
      return {
        type: 'snapshot',
        edits: dto.edits.map(toEdit),
        stats: toStats(dto.stats),
        status: toStatus(dto.status),
        summary: toSummary(dto.summary),
        flags: dto.flags.map(toFlag),
      }
    case 'edits':
      return { type: 'edits', edits: dto.edits.map(toEdit) }
    case 'stats':
      return { type: 'stats', stats: toStats(dto) }
    case 'status':
      return { type: 'status', status: toStatus(dto) }
    case 'summary':
      return { type: 'summary', summary: toSummary(dto) }
    case 'flag':
      return { type: 'flag', flag: toFlag(dto.flag) }
  }
}

function toEdit(dto: EditDto): Edit {
  return {
    id: dto.id,
    type: dto.type,
    wiki: dto.wiki,
    title: dto.title,
    user: dto.user,
    comment: dto.comment,
    isBot: dto.bot,
    happenedAt: toDate(dto.timestamp),
    sizeChange: dto.size_change,
    url: dto.url,
  }
}

function toStats(dto: StatsDto): PulseStats {
  return {
    editsPerMinute: dto.edits_per_minute,
    topPages: dto.top_pages.map(toPageCount),
    topArticles: dto.top_articles.map(toPageCount),
    isWarmingUp: dto.warming_up,
  }
}

function toPageCount({ wiki, title, edits }: PageCountDto): PageCount {
  return { wiki, title, edits }
}

function toStatus(dto: StatusDto): StreamStatus {
  return { mode: dto.mode, connected: dto.connected }
}

function toSummary(dto: SummaryDto): Summary {
  return {
    text: dto.text,
    dataTime: dto.data_time === null ? null : toDate(dto.data_time),
    isAvailable: dto.available,
    isSample: dto.provider === 'fake',
  }
}

const verdicts: Record<FlagDto['verdict'], Verdict> = {
  waiting: 'waiting',
  suspicious: 'suspicious',
  probably_fine: 'probablyFine',
  not_checked: 'notChecked',
}

function toFlag(dto: FlagDto): Flag {
  return {
    edit: toEdit(dto.edit),
    ruleReasons: dto.rule_reasons,
    isStrong: dto.strong,
    verdict: verdicts[dto.verdict],
    aiReason: dto.ai_reason,
    isActive: dto.active,
  }
}

function toDate(seconds: number): Date {
  return new Date(seconds * 1000) // JavaScript dates use milliseconds
}

// --- Checks ---
// These cover the parts that would crash the page if they were missing. The fields inside
// each edit are trusted, because our own backend has already cleaned them.

function isMessageDto(value: unknown): value is MessageDto {
  if (!isObject(value)) return false
  switch (value.type) {
    case 'snapshot':
      return (
        isList(value.edits) &&
        isStatsDto(value.stats) &&
        isStatusDto(value.status) &&
        isSummaryDto(value.summary) &&
        Array.isArray(value.flags) &&
        value.flags.every(isFlagDto)
      )
    case 'edits':
      return isList(value.edits)
    case 'stats':
      return isStatsDto(value)
    case 'status':
      return isStatusDto(value)
    case 'summary':
      return isSummaryDto(value)
    case 'flag':
      return isFlagDto(value.flag)
    default:
      return false
  }
}

function isStatsDto(value: unknown): value is StatsDto {
  return (
    isObject(value) &&
    typeof value.edits_per_minute === 'number' &&
    isList(value.top_pages) &&
    isList(value.top_articles)
  )
}

function isStatusDto(value: unknown): value is StatusDto {
  return isObject(value) && typeof value.connected === 'boolean'
}

function isSummaryDto(value: unknown): value is SummaryDto {
  return isObject(value) && (value.text === null || typeof value.text === 'string')
}

function isFlagDto(value: unknown): value is FlagDto {
  return isObject(value) && isObject(value.edit) && Array.isArray(value.rule_reasons)
}

/** A list of objects, so reading a field from an item can never crash. */
function isList(value: unknown): boolean {
  return Array.isArray(value) && value.every(isObject)
}

function isObject(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null
}
