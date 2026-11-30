/** Presentation helpers shared by the pages. */

const dateTimeFormatter = new Intl.DateTimeFormat('ru-RU', {
  dateStyle: 'short',
  timeStyle: 'short',
})

export function formatDateTime(value: string): string {
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) {
    return value
  }
  return dateTimeFormatter.format(date)
}

const STATUS_LABELS: Record<string, string> = {
  proved: 'Доказано',
  not_proved: 'Не доказано',
  timeout: 'Превышено время',
  engine_unavailable: 'Движок недоступен',
  request_error: 'Ошибка запроса',
}

export function statusLabel(status: string | null): string {
  if (status === null) {
    return 'Нет запусков'
  }
  return STATUS_LABELS[status] ?? status
}

export function statusClass(status: string | null): string {
  if (status === null) {
    return 'badge badge-neutral'
  }
  if (status === 'proved') {
    return 'badge badge-success'
  }
  if (status === 'not_proved') {
    return 'badge badge-warning'
  }
  return 'badge badge-danger'
}

export function formatDuration(milliseconds: number): string {
  if (milliseconds < 1000) {
    return `${milliseconds} мс`
  }
  return `${(milliseconds / 1000).toFixed(2)} с`
}
