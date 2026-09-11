import {
  ActivityIcon,
  ChevronRightIcon,
  ClockIcon,
  ListIcon,
  ShieldAlertIcon,
  TimerIcon,
  WaypointsIcon,
} from 'lucide-react'
import { useCallback, useEffect, useState } from 'react'
import { Bar, CartesianGrid, ComposedChart, Line, XAxis, YAxis } from 'recharts'

import api from '@/api'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { ChartContainer, ChartTooltip, ChartTooltipContent } from '@/components/ui/chart'
import { Empty, EmptyContent, EmptyDescription, EmptyHeader, EmptyMedia, EmptyTitle } from '@/components/ui/empty'
import { Skeleton } from '@/components/ui/skeleton'
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table'
import { useAppMeta } from '@/hooks/useAppMeta'
import { useErrorHandler } from '@/hooks/useErrorHandler'
import type {
  CallLogItem,
  CallLogPage,
  CallOutcome,
  DashboardRange,
  DashboardStats,
} from '@/types/api'
import { cn } from '@/lib/utils'

const RANGE_OPTIONS: Array<{ value: DashboardRange; label: string }> = [
  { value: '24h', label: '24 小时' },
  { value: '7d', label: '7 天' },
  { value: '30d', label: '30 天' },
]

const trendChartConfig = {
  total: { label: '请求数', color: 'var(--color-chart-1)' },
  blocked: { label: '拦截数', color: 'var(--color-chart-2)' },
} satisfies Parameters<typeof ChartContainer>[0]['config']

const OUTCOME_META: Record<CallOutcome, { label: string; variant: 'secondary' | 'destructive' | 'outline' }> = {
  success: { label: '成功', variant: 'secondary' },
  blocked: { label: '已拦截', variant: 'destructive' },
  upstream_error: { label: '上游错误', variant: 'outline' },
}

const truncateLabel = (value: unknown, maxLength = 10) => {
  if (value === null || value === undefined) return '--'
  const text = String(value)
  return text.length > maxLength ? `${text.slice(0, maxLength)}…` : text
}

const formatDuration = (ms: number) => (ms >= 1000 ? `${(ms / 1000).toFixed(1)}s` : `${ms}ms`)

const formatDateTime = (value: string | null | undefined, timeZone?: string) => {
  if (!value) return '-'
  const date = new Date(value)
  if (timeZone) {
    try {
      return new Intl.DateTimeFormat('zh-CN', { timeZone, dateStyle: 'short', timeStyle: 'medium' }).format(date)
    } catch {
      // 无效时区标识时回退本地格式
    }
  }
  return date.toLocaleString('zh-CN')
}

const HomeSkeleton = () => (
  <div className="flex flex-col gap-5">
    <div className="flex flex-col gap-4 border-b pb-5 md:flex-row md:items-end md:justify-between">
      <div className="flex flex-col gap-3">
        <Skeleton className="h-8 w-56" />
        <Skeleton className="h-4 w-72" />
      </div>
      <div className="flex gap-2">
        {[0, 1, 2].map((index) => (
          <Skeleton key={index} className="h-8 w-20" />
        ))}
      </div>
    </div>
    <div className="grid gap-4 md:grid-cols-3">
      {[0, 1, 2].map((index) => (
        <Card key={index}>
          <CardContent className="p-6">
            <Skeleton className="h-4 w-16" />
            <Skeleton className="mt-3 h-8 w-24" />
            <Skeleton className="mt-2 h-3 w-32" />
          </CardContent>
        </Card>
      ))}
    </div>
    <Card>
      <CardContent className="p-6">
        <Skeleton className="h-72 w-full" />
      </CardContent>
    </Card>
    <div className="grid gap-4 lg:grid-cols-2">
      {[0, 1].map((index) => (
        <Card key={index}>
          <CardContent className="flex flex-col gap-4 p-6">
            {[0, 1, 2, 3].map((row) => (
              <div key={row} className="flex flex-col gap-2">
                <Skeleton className="h-4 w-32" />
                <Skeleton className="h-2 w-full rounded-full" />
              </div>
            ))}
          </CardContent>
        </Card>
      ))}
    </div>
    <Card>
      <CardContent className="p-6">
        {[0, 1, 2, 3, 4].map((row) => (
          <Skeleton key={row} className="mb-2 h-10 w-full rounded-xl" />
        ))}
      </CardContent>
    </Card>
  </div>
)

const Home = () => {
  const [range, setRange] = useState<DashboardRange>('7d')
  const [stats, setStats] = useState<DashboardStats | null>(null)
  const [statsLoading, setStatsLoading] = useState(true)
  const [logs, setLogs] = useState<CallLogItem[]>([])
  const [logsTotal, setLogsTotal] = useState(0)
  const [logsLoading, setLogsLoading] = useState(true)
  const [nextCursor, setNextCursor] = useState<string | null>(null)

  const appMeta = useAppMeta()
  const { handleError, handleBusinessError } = useErrorHandler()

  const fetchStats = useCallback(
    async (rangeKey: DashboardRange) => {
      setStatsLoading(true)
      try {
        const response = await api.dashboards.getStats(rangeKey)
        if (response.code === 200) {
          setStats(response.data)
        } else {
          handleBusinessError(response)
        }
      } catch (error) {
        handleError(error, '获取统计数据失败')
      } finally {
        setStatsLoading(false)
      }
    },
    [handleError, handleBusinessError],
  )

  const fetchLogs = useCallback(
    async (cursor?: string) => {
      setLogsLoading(true)
      try {
        const response = await api.dashboards.getLogs(10, cursor)
        if (response.code === 200 && response.data) {
          const page: CallLogPage = response.data
          setLogs((current) => (cursor ? [...current, ...page.data] : page.data))
          setLogsTotal(page.total)
          setNextCursor(page.has_more ? page.next_cursor : null)
        } else {
          handleBusinessError(response)
        }
      } catch (error) {
        handleError(error, '获取调用明细失败')
      } finally {
        setLogsLoading(false)
      }
    },
    [handleError, handleBusinessError],
  )

  useEffect(() => {
    void fetchStats(range)
    void fetchLogs()
  }, [fetchStats, fetchLogs, range])

  const handleRangeChange = (next: DashboardRange) => {
    setRange(next)
  }

  const kpi = stats?.kpi
  const proxyTop = stats?.proxy_top ?? []
  const ruleTop = stats?.rule_top ?? []
  const maxProxyTotal = Math.max(1, ...proxyTop.map((item) => item.total))
  const maxRuleCount = Math.max(1, ...ruleTop.map((item) => item.count))
  const hasData = Boolean(kpi && kpi.total > 0)

  return (
    <div className="flex flex-col gap-5">
      <section className="flex flex-col gap-4 border-b pb-5 md:flex-row md:items-end md:justify-between">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight">仪表盘</h1>
          <p className="text-sm text-muted-foreground">代理调用与规则命中的业务统计，仅展示您自己的数据</p>
        </div>
        <div className="inline-flex w-fit rounded-lg border p-0.5">
          {RANGE_OPTIONS.map((option) => (
            <button
              key={option.value}
              type="button"
              className={cn(
                'rounded-md px-3 py-1.5 text-sm font-medium transition-colors',
                range === option.value ? 'bg-primary/10 text-primary' : 'text-muted-foreground hover:text-foreground',
              )}
              onClick={() => handleRangeChange(option.value)}
            >
              {option.label}
            </button>
          ))}
        </div>
      </section>

      {statsLoading && !stats ? (
        <HomeSkeleton />
      ) : (
        <>
          <div className="grid gap-4 md:grid-cols-3">
            <Card>
              <CardHeader className="pb-0">
                <div className="flex items-start justify-between">
                  <div className="flex flex-col gap-2">
                    <CardDescription>总请求数</CardDescription>
                    <CardTitle className="text-2xl">{kpi?.total ?? 0}</CardTitle>
                  </div>
                  <div className="flex size-9 items-center justify-center rounded-lg bg-muted text-muted-foreground">
                    <ActivityIcon className="size-4" />
                  </div>
                </div>
              </CardHeader>
              <CardContent className="pt-0">
                <p className="text-sm text-muted-foreground">所选时间范围内进入守门链路的调用总量</p>
              </CardContent>
            </Card>
            <Card>
              <CardHeader className="pb-0">
                <div className="flex items-start justify-between">
                  <div className="flex flex-col gap-2">
                    <CardDescription>拦截数</CardDescription>
                    <CardTitle className="text-2xl">{kpi?.blocked ?? 0}</CardTitle>
                  </div>
                  <div className="flex size-9 items-center justify-center rounded-lg bg-muted text-muted-foreground">
                    <ShieldAlertIcon className="size-4" />
                  </div>
                </div>
              </CardHeader>
              <CardContent className="pt-0">
                <p className="text-sm text-muted-foreground">拦截率 {kpi?.blocked_rate ?? 0}%</p>
              </CardContent>
            </Card>
            <Card>
              <CardHeader className="pb-0">
                <div className="flex items-start justify-between">
                  <div className="flex flex-col gap-2">
                    <CardDescription>平均耗时</CardDescription>
                    <CardTitle className="text-2xl">{formatDuration(kpi?.avg_duration_ms ?? 0)}</CardTitle>
                  </div>
                  <div className="flex size-9 items-center justify-center rounded-lg bg-muted text-muted-foreground">
                    <TimerIcon className="size-4" />
                  </div>
                </div>
              </CardHeader>
              <CardContent className="pt-0">
                <p className="text-sm text-muted-foreground">从进入链路到返回结果的平均端到端耗时</p>
              </CardContent>
            </Card>
          </div>

          <Card>
            <CardHeader>
              <CardTitle>请求趋势</CardTitle>
              <CardDescription>请求数与拦截数随时间变化</CardDescription>
            </CardHeader>
            <CardContent>
              {hasData ? (
                <ChartContainer config={trendChartConfig} className="h-72 w-full rounded-xl border bg-muted/10 p-4">
                  <ComposedChart data={stats?.trend ?? []} margin={{ left: 4, right: 12 }}>
                    <CartesianGrid vertical={false} strokeDasharray="4 4" />
                    <XAxis
                      dataKey="label"
                      tickLine={false}
                      axisLine={false}
                      minTickGap={18}
                      tickFormatter={(value) => truncateLabel(value)}
                    />
                    <YAxis tickLine={false} axisLine={false} width={36} allowDecimals={false} />
                    <ChartTooltip cursor={false} content={<ChartTooltipContent indicator="line" />} />
                    <Bar dataKey="total" fill="var(--color-total)" radius={[4, 4, 0, 0]} />
                    <Line
                      dataKey="blocked"
                      stroke="var(--color-blocked)"
                      strokeWidth={2}
                      dot={false}
                      type="monotone"
                    />
                  </ComposedChart>
                </ChartContainer>
              ) : (
                <Empty className="border bg-muted/20 py-10">
                  <EmptyHeader>
                    <EmptyMedia variant="icon">
                      <ActivityIcon />
                    </EmptyMedia>
                    <EmptyTitle>还没有调用数据</EmptyTitle>
                    <EmptyDescription>接入方调用代理后，这里会展示请求量与拦截趋势</EmptyDescription>
                  </EmptyHeader>
                  <EmptyContent>
                    <Button variant="outline" onClick={() => window.location.assign('/proxies')}>
                      <WaypointsIcon data-icon="inline-start" />
                      查看代理接入信息
                    </Button>
                  </EmptyContent>
                </Empty>
              )}
            </CardContent>
          </Card>

          <div className="grid gap-4 lg:grid-cols-2">
            <Card>
              <CardHeader>
                <CardTitle>按代理分布</CardTitle>
                <CardDescription>请求数 Top 10（含拦截占比）</CardDescription>
              </CardHeader>
              <CardContent className="flex flex-col gap-4">
                {proxyTop.length > 0 ? (
                  proxyTop.map((item) => (
                    <div key={item.proxy_id} className="flex flex-col gap-1.5">
                      <div className="flex items-center justify-between gap-2 text-sm">
                        <span className="truncate font-medium">{item.proxy_name}</span>
                        <span className="shrink-0 text-muted-foreground">
                          {item.total} 次 · 拦截 {item.blocked}
                        </span>
                      </div>
                      <div className="flex h-2 w-full overflow-hidden rounded-full bg-muted">
                        <div
                          className="h-full bg-primary/70"
                          style={{ width: `${(item.total / maxProxyTotal) * 100}%` }}
                        >
                          <div
                            className="h-full bg-destructive/80"
                            style={{ width: `${item.total ? (item.blocked / item.total) * 100 : 0}%` }}
                          />
                        </div>
                      </div>
                    </div>
                  ))
                ) : (
                  <p className="py-6 text-center text-sm text-muted-foreground">所选时间范围内暂无代理调用</p>
                )}
              </CardContent>
            </Card>
            <Card>
              <CardHeader>
                <CardTitle>按规则分布</CardTitle>
                <CardDescription>拦截命中数 Top 10</CardDescription>
              </CardHeader>
              <CardContent className="flex flex-col gap-4">
                {ruleTop.length > 0 ? (
                  ruleTop.map((item) => (
                    <div key={item.rule_id} className="flex flex-col gap-1.5">
                      <div className="flex items-center justify-between gap-2 text-sm">
                        <span className="truncate font-medium">{item.rule_name}</span>
                        <span className="shrink-0 text-muted-foreground">{item.count} 次</span>
                      </div>
                      <div className="h-2 w-full rounded-full bg-muted">
                        <div
                          className="h-full rounded-full bg-destructive/70"
                          style={{ width: `${(item.count / maxRuleCount) * 100}%` }}
                        />
                      </div>
                    </div>
                  ))
                ) : (
                  <p className="py-6 text-center text-sm text-muted-foreground">所选时间范围内暂无拦截命中</p>
                )}
              </CardContent>
            </Card>
          </div>

          <Card>
            <CardHeader>
              <div className="flex items-center justify-between">
                <div>
                  <CardTitle>最近调用</CardTitle>
                  <CardDescription>共 {logsTotal} 条记录</CardDescription>
                </div>
                <div className="flex size-9 items-center justify-center rounded-lg bg-muted text-muted-foreground">
                  <ListIcon className="size-4" />
                </div>
              </div>
            </CardHeader>
            <CardContent className="pt-0">
              {logs.length > 0 || logsLoading ? (
                <>
                  <Table>
                    <TableHeader>
                      <TableRow>
                        <TableHead className="text-muted-foreground">时间</TableHead>
                        <TableHead>代理</TableHead>
                        <TableHead>流式</TableHead>
                        <TableHead>状态</TableHead>
                        <TableHead>命中规则</TableHead>
                        <TableHead className="text-right text-muted-foreground">耗时</TableHead>
                        <TableHead>错误信息</TableHead>
                      </TableRow>
                    </TableHeader>
                    <TableBody>
                      {logs.map((log) => {
                        const meta = OUTCOME_META[log.outcome] ?? OUTCOME_META.success
                        return (
                          <TableRow key={log.id}>
                            <TableCell className="text-muted-foreground">{formatDateTime(log.created_at, appMeta.timezone)}</TableCell>
                            <TableCell className="font-medium">{log.proxy_name}</TableCell>
                            <TableCell>{log.stream ? '是' : '否'}</TableCell>
                            <TableCell>
                              <Badge variant={meta.variant}>{meta.label}</Badge>
                            </TableCell>
                            <TableCell>{log.blocked_rule_name || '-'}</TableCell>
                            <TableCell className="text-right text-muted-foreground">
                              {formatDuration(log.duration_ms)}
                            </TableCell>
                            <TableCell className="max-w-[16rem] truncate text-muted-foreground">
                              {log.error_message || '-'}
                            </TableCell>
                          </TableRow>
                        )
                      })}
                      {logsLoading ? (
                        <TableRow>
                          <TableCell colSpan={7}>
                            <Skeleton className="h-8 w-full" />
                          </TableCell>
                        </TableRow>
                      ) : null}
                    </TableBody>
                  </Table>
                  {nextCursor ? (
                    <div className="mt-3 flex justify-center">
                      <Button variant="outline" size="sm" disabled={logsLoading} onClick={() => void fetchLogs(nextCursor)}>
                        加载更多
                        <ChevronRightIcon data-icon="inline-end" />
                      </Button>
                    </div>
                  ) : null}
                </>
              ) : (
                <Empty className="border bg-muted/20 py-8">
                  <EmptyHeader>
                    <EmptyMedia variant="icon">
                      <ClockIcon />
                    </EmptyMedia>
                    <EmptyTitle>暂无调用记录</EmptyTitle>
                    <EmptyDescription>接入方调用代理后，这里会展示最近的调用明细</EmptyDescription>
                  </EmptyHeader>
                </Empty>
              )}
            </CardContent>
          </Card>
        </>
      )}
    </div>
  )
}

export default Home
