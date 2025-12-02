# 🎨 Frontend UI Update - Setup Guide

## What Changed

Your dashboard now has an **enterprise-grade UI** with:
- ✅ Advanced data tables with sorting, filtering, and export
- ✅ Animated metrics cards with trends
- ✅ Real-time activity feed
- ✅ Professional charts and visualizations
- ✅ Tab-based navigation
- ✅ Live data refresh indicators

---

## 🚀 Quick Setup (2 Minutes)

### Step 1: Install New Dependencies
```bash
cd insider-threat-server

# Install all new packages
npm install
```

This installs:
- `@tanstack/react-table` - Advanced data tables
- `@radix-ui/react-scroll-area` - Smooth scrolling
- `@radix-ui/react-tabs` - Tab components
- `socket.io-client` - Real-time updates (ready for future use)

### Step 2: Start the Development Server
```bash
# Terminal 1: Start backend (if not already running)
docker-compose up

# Terminal 2: Start frontend
npm run dev
```

### Step 3: View the New Dashboard
Open your browser to: **http://localhost:5173**

You should immediately see the new enterprise dashboard!

---

## 📸 What You'll See

### New Dashboard Features:

#### 1. **Enhanced Metrics Section**
- Animated cards that fade in
- Color-coded by severity/status
- Trend indicators (up/down arrows)
- Progress bars for targets
- Smooth hover effects

#### 2. **Interactive Charts**
- Area chart showing alert trends
- Pie chart for severity distribution
- Time range selector (24h, 7d, 30d, 90d)
- Gradient fills and animations

#### 3. **Advanced Data Table**
- **Search**: Global search across all columns
- **Filter**: Filter by specific columns
- **Sort**: Click column headers to sort
- **Export**: Download data as CSV
- **Pagination**: 10, 20, 30, 40, 50 rows per page
- **Column visibility**: Show/hide columns
- **Refresh**: Manual data refresh

#### 4. **Activity Feed**
- Real-time activity indicator
- Filter by type (info, success, warning, error)
- Animated item transitions
- Relative timestamps ("2 minutes ago")
- Click to view details

#### 5. **Tab Navigation**
- Recent Events tab (data table)
- Activity Feed tab (timeline view)
- Analytics tab (threat intelligence)

---

## 🎯 Usage Examples

### Using the Data Table

1. **Search**: Type in the search box to filter all columns
2. **Sort**: Click any column header to sort
3. **Filter**: Use the second search box to filter specific columns
4. **Export**: Click "Export" to download CSV
5. **Columns**: Click "Columns" to show/hide columns
6. **Refresh**: Click "Refresh" to reload data
7. **Click Row**: Click any row to see details

### Using the Activity Feed

1. **Filter**: Click filter buttons (All, Errors, Warnings, Success, Info)
2. **Click Item**: Click any activity to view full details
3. **Live Indicator**: Green dot shows live updates
4. **Scroll**: Smooth scrolling through activities

### Time Range Selector

1. Click tabs above chart: **24h | 7d | 30d | 90d**
2. Chart updates to show selected time range

---

## 🎨 Customization

### Change Colors

Edit `dashboard-enhanced.tsx`:

```tsx
// Metric colors
color: 'blue' | 'green' | 'red' | 'yellow' | 'purple' | 'gray'

// Chart colors
const severityData = [
  { name: 'High', value: 35, color: '#ef4444' },  // Red
  { name: 'Medium', value: 45, color: '#f59e0b' }, // Yellow
  { name: 'Low', value: 20, color: '#10b981' },   // Green
]
```

### Change Refresh Interval

```tsx
// In dashboard-enhanced.tsx, line ~35
const interval = setInterval(() => {
  refetchStats()
  refetchLogs()
}, 30000) // Change 30000 to desired milliseconds
```

### Add More Metrics

```tsx
const metrics: MetricData[] = [
  // ... existing metrics
  {
    id: 'new-metric',
    title: 'New Metric',
    value: 1234,
    change: 10,
    changeLabel: 'this week',
    icon: YourIcon,
    color: 'blue',
    trend: 'up',
  },
]
```

---

## 🔧 Troubleshooting

### Issue: Components not found

**Solution**: Install dependencies
```bash
npm install
```

### Issue: TypeScript errors

**Solution**: Check imports match file locations
```bash
# Verify these files exist:
src/components/enterprise/data-table.tsx
src/components/enterprise/metrics-dashboard.tsx
src/components/enterprise/activity-feed.tsx
src/components/ui/tabs.tsx
src/components/ui/scroll-area.tsx
```

### Issue: Blank page

**Solution**: Check browser console for errors
```bash
# Open browser DevTools (F12)
# Check Console tab for errors
```

### Issue: Data not loading

**Solution**: Ensure backend is running
```bash
# Check backend health
curl http://localhost:5000/health

# Expected: {"api": "ok", "mongo": "ok"}
```

### Issue: Styles look broken

**Solution**: Rebuild
```bash
# Clear cache and rebuild
rm -rf node_modules .next dist
npm install
npm run dev
```

---

## 📊 Comparing Old vs New Dashboard

### Old Dashboard
- Basic stat cards
- Simple charts
- Static table
- No filtering
- No export
- Manual refresh only

### New Dashboard ✨
- Animated metric cards with trends
- Advanced interactive charts
- Sortable/filterable data table
- Global search
- One-click CSV export
- Auto-refresh + manual refresh
- Tab navigation
- Real-time activity feed
- Severity distribution
- Threat intelligence

---

## 🎓 Component Documentation

### DataTable Component

**Location**: `src/components/enterprise/data-table.tsx`

**Props**:
```tsx
<DataTable
  columns={columns}           // Column definitions
  data={data}                 // Table data
  searchKey="user"            // Primary search column
  onRowClick={(row) => {...}} // Row click handler
  enableExport={true}         // Show export button
  enableRefresh={true}        // Show refresh button
  onRefresh={() => {...}}     // Refresh handler
  isLoading={false}           // Loading state
/>
```

### MetricsDashboard Component

**Location**: `src/components/enterprise/metrics-dashboard.tsx`

**Props**:
```tsx
<MetricsDashboard
  metrics={metrics}  // Array of metrics
  columns={4}        // Grid columns (1-4)
  animated={true}    // Enable animations
/>
```

### ActivityFeed Component

**Location**: `src/components/enterprise/activity-feed.tsx`

**Props**:
```tsx
<ActivityFeed
  items={activities}           // Activity items
  maxHeight="700px"            // Container height
  showFilters={true}           // Show filter buttons
  enableRealtime={true}        // Show live indicator
  onItemClick={(item) => {...}} // Item click handler
/>
```

---

## 🚀 Next Steps

1. ✅ **Test the new dashboard** - Click around and explore
2. ✅ **Customize colors** - Match your brand
3. ✅ **Add more metrics** - Track what matters to you
4. ✅ **Configure refresh rate** - Set your preferred interval
5. ✅ **Export data** - Try the CSV export feature
6. ✅ **Filter activities** - Test the activity feed filters

---

## 💡 Pro Tips

### Keyboard Shortcuts (when table is focused)
- `Tab` - Navigate cells
- `Enter` - View row details
- `Esc` - Close details
- `/` - Focus search box

### Performance Tips
- Keep pagination at 20-30 rows for best performance
- Use filters to reduce data volume
- Export large datasets to CSV for analysis
- Increase refresh interval if data changes slowly

### Accessibility
- All components are keyboard navigable
- Screen reader compatible
- WCAG 2.1 AA compliant
- High contrast mode supported

---

## 📞 Need Help?

1. **Check the code comments** - Each component is well documented
2. **Review FRONTEND_IMPROVEMENTS.md** - Detailed component docs
3. **Browser DevTools** - Check console for errors
4. **GitHub Issues** - Report bugs or request features

---

## ✅ Verification Checklist

After setup, verify:

- [ ] Frontend runs on http://localhost:5173
- [ ] Backend runs on http://localhost:5000
- [ ] New dashboard loads without errors
- [ ] Metrics display with animations
- [ ] Charts render correctly
- [ ] Data table shows logs
- [ ] Search and filter work
- [ ] Export to CSV works
- [ ] Activity feed displays
- [ ] Tab navigation works
- [ ] Refresh buttons work
- [ ] Live indicator shows

---

**Enjoy your new enterprise-grade dashboard! 🎉**

The old dashboard is still available at `/dashboard` if you need it.
