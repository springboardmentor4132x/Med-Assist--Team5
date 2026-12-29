
import { useCallback, useEffect, useState } from 'react';

import {
  Chart as ChartJS,
  CategoryScale,
  LinearScale,
  BarElement,
  ArcElement,
  PointElement,
  LineElement,
  Title,
  Tooltip,
  Legend,
} from 'chart.js';

import { Bar, Doughnut, Line } from 'react-chartjs-2';

import { adminService } from '../services/adminService';
import '../admin-analytics.css';

ChartJS.register(
  CategoryScale,
  LinearScale,
  BarElement,
  ArcElement,
  PointElement,
  LineElement,
  Title,
  Tooltip,
  Legend
);

const chartOptions = {
  responsive: true,
  maintainAspectRatio: false,
  plugins: {
    legend: {
      position: 'bottom',
    },
  },
};

function StatCard({ title, value }) {
  return (
    <div className="analytics-stat-card">
      <h4>{title}</h4>
      <p>{value ?? 0}</p>
    </div>
  );
}

function ChartPanel({ title, children }) {
  return (
    <section className="analytics-panel">
      <h3>{title}</h3>
      {children}
    </section>
  );
}

function EmptyChart({ message = 'No data available' }) {
  return <p className="analytics-empty">{message}</p>;
}

function AdminAnalytics({ token }) {
  const [summary, setSummary] = useState(null);
  const [disease, setDisease] = useState(null);
  const [symptoms, setSymptoms] = useState(null);
  const [healthcare, setHealthcare] = useState(null);
  const [performance, setPerformance] = useState(null);

  const [startDate, setStartDate] = useState('');
  const [endDate, setEndDate] = useState('');

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  // Fetch all five Module 7 analytics APIs.
  const fetchAnalytics = useCallback(
    async (applyDates = false, dateRange = {}) => {
      if (!token) {
        setError('Admin authentication token is unavailable.');
        setLoading(false);
        return;
      }

      setLoading(true);
      setError('');

      const params = applyDates
        ? {
            start_date: dateRange.startDate || undefined,
            end_date: dateRange.endDate || undefined,
          }
        : {};

      try {
        const [
          summaryData,
          diseaseData,
          symptomData,
          healthcareData,
          performanceData,
        ] = await Promise.all([
          adminService.getAnalyticsSummary(token, params),
          adminService.getDiseaseDistribution(token, params),
          adminService.getSymptomTrends(token, params),
          adminService.getHealthcareInsights(token, params),
          adminService.getSystemPerformance(token),
        ]);

        setSummary(summaryData);
        setDisease(diseaseData);
        setSymptoms(symptomData);
        setHealthcare(healthcareData);
        setPerformance(performanceData);
      } catch (err) {
        console.error('Analytics loading error:', err);

        setError(
          err.message || 'Unable to load analytics. Please try again.'
        );
      } finally {
        setLoading(false);
      }
    },
    [token]
  );

  // Load analytics when the component is mounted or token changes.
  useEffect(() => {
    const timerId = setTimeout(() => {
      fetchAnalytics(false);
    }, 0);

    return () => clearTimeout(timerId);
  }, [fetchAnalytics]);


  // Disease distribution chart.
  const diseaseChartData = {
    labels:
      disease?.disease_distribution?.map(
        (item) => item.disease
      ) || [],

    datasets: [
      {
        label: 'Saved reports',
        data:
          disease?.disease_distribution?.map(
            (item) => item.count
          ) || [],

        backgroundColor: [
          '#16A36A',
          '#3498DB',
          '#F39C12',
          '#9B59B6',
          '#E74C3C',
          '#1ABC9C',
        ],
      },
    ],
  };

  // Experimental model score ranges.
  const scoreRanges = disease?.experimental_score_ranges || {};

  const scoreChartData = {
    labels: Object.keys(scoreRanges),

    datasets: [
      {
        label: 'Number of reports',
        data: Object.values(scoreRanges),
        backgroundColor: '#3498DB',
      },
    ],
  };

  // Frequent symptoms chart.
  const symptomChartData = {
    labels:
      symptoms?.frequent_symptoms?.map(
        (item) => item.symptom
      ) || [],

    datasets: [
      {
        label: 'Frequency',
        data:
          symptoms?.frequent_symptoms?.map(
            (item) => item.count
          ) || [],

        backgroundColor: '#16A36A',
      },
    ],
  };

  // Weekly trends chart.
  const weeklyChartData = {
    labels:
      symptoms?.weekly_trends?.map(
        (item) => item.week
      ) || [],

    datasets: [
      {
        label: 'Weekly assessments',
        data:
          symptoms?.weekly_trends?.map(
            (item) => item.assessments
          ) || [],

        borderColor: '#3498DB',
        backgroundColor: '#3498DB',
        tension: 0.3,
      },
    ],
  };

  // Monthly trends chart.
  const monthlyChartData = {
    labels:
      symptoms?.monthly_trends?.map(
        (item) => item.month
      ) || [],

    datasets: [
      {
        label: 'Monthly assessments',
        data:
          symptoms?.monthly_trends?.map(
            (item) => item.assessments
          ) || [],

        borderColor: '#16A36A',
        backgroundColor: '#16A36A',
        tension: 0.3,
      },
    ],
  };

  // Risk analytics.
  const severity =
    healthcare?.risk_severity_distribution || {};

  const riskCategories =
    healthcare?.risk_category_distribution || {};

  const severityChartData = {
    labels: Object.keys(severity),

    datasets: [
      {
        label: 'Risk severity',
        data: Object.values(severity),

        backgroundColor: [
          '#2ECC71',
          '#F1C40F',
          '#E74C3C',
          '#95A5A6',
        ],
      },
    ],
  };

  const riskCategoryChartData = {
    labels: Object.keys(riskCategories),

    datasets: [
      {
        label: 'Risk categories',
        data: Object.values(riskCategories),

        backgroundColor: [
          '#2ECC71',
          '#F1C40F',
          '#E74C3C',
          '#95A5A6',
        ],
      },
    ],
  };

  const metrics = performance?.performance_metrics || {};

  // Loading state.
  if (loading) {
    return (
      <div className="analytics-container">
        <p className="analytics-loading">
          Loading analytics dashboard...
        </p>
      </div>
    );
  }

  return (
    <div className="analytics-container">

      {/* Dashboard heading */}
      <div className="analytics-heading">
        <div>
          <h2>Analytics Dashboard</h2>
          <p>
            Application statistics, symptom trends, healthcare
            insights and system performance.
          </p>
        </div>

        <button
          className="analytics-refresh-button"
          onClick={() => fetchAnalytics(true, { startDate, endDate })}
        >
          Refresh Data
        </button>
      </div>

      {error && (
        <div className="analytics-error">
          {error}
        </div>
      )}

      {/* Date filters */}
      <section className="analytics-filter">
        <h3>Filter Analytics by Date</h3>

        <div className="analytics-filter-controls">
          <label>
            Start Date
            <input
              type="date"
              value={startDate}
              onChange={(e) => setStartDate(e.target.value)}
            />
          </label>

          <label>
            End Date
            <input
              type="date"
              value={endDate}
              onChange={(e) => setEndDate(e.target.value)}
            />
          </label>

          <button
            onClick={() => fetchAnalytics(true)}
            disabled={loading}
          >
            Apply Filters
          </button>

          <button
            className="analytics-clear-button"
            onClick={() => {
  setStartDate('');
  setEndDate('');
  fetchAnalytics(false);
}}
            disabled={loading}
          >
            Clear Filters
          </button>
        </div>
      </section>

      {/* Application overview */}
      <h3 className="analytics-section-title">
        Application Overview
      </h3>

      <div className="analytics-stats-grid">
        <StatCard
          title="Total Users"
          value={summary?.total_users}
        />

        <StatCard
          title="Symptom Assessments"
          value={summary?.total_symptom_assessments}
        />

        <StatCard
          title="Risk Assessments"
          value={summary?.total_risk_assessments}
        />

        <StatCard
          title="Saved Health Reports"
          value={summary?.total_health_reports}
        />
      </div>

      {/* Disease prediction analytics */}
      <h3 className="analytics-section-title">
        Disease Prediction Analytics
      </h3>

      <div className="analytics-grid">
        <ChartPanel title="Disease Distribution in Saved Reports">
          {disease?.disease_distribution?.length ? (
            <div className="analytics-chart doughnut-chart">
              <Doughnut
                data={diseaseChartData}
                options={chartOptions}
              />
            </div>
          ) : (
            <EmptyChart />
          )}

          <p className="analytics-note">
            This chart represents saved health reports, not every
            prediction generated by the application.
          </p>
        </ChartPanel>

        <ChartPanel title="Experimental Model Score Ranges">
          {Object.keys(scoreRanges).length ? (
            <div className="analytics-chart">
              <Bar
                data={scoreChartData}
                options={chartOptions}
              />
            </div>
          ) : (
            <EmptyChart />
          )}

          <p className="analytics-note">
            Experimental model scores are not clinical probabilities.
          </p>
        </ChartPanel>
      </div>

      {/* Symptom trends */}
      <h3 className="analytics-section-title">
        Symptom Trend Analysis
      </h3>

      <div className="analytics-grid">
        <ChartPanel title="Frequently Reported Symptoms">
          {symptoms?.frequent_symptoms?.length ? (
            <div className="analytics-chart">
              <Bar
                data={symptomChartData}
                options={{
                  ...chartOptions,
                  indexAxis: 'y',
                }}
              />
            </div>
          ) : (
            <EmptyChart />
          )}
        </ChartPanel>

        <ChartPanel title="Weekly Assessment Trends">
          {symptoms?.weekly_trends?.length ? (
            <div className="analytics-chart">
              <Line
                data={weeklyChartData}
                options={chartOptions}
              />
            </div>
          ) : (
            <EmptyChart />
          )}
        </ChartPanel>

        <ChartPanel title="Monthly Assessment Trends">
          {symptoms?.monthly_trends?.length ? (
            <div className="analytics-chart">
              <Line
                data={monthlyChartData}
                options={chartOptions}
              />
            </div>
          ) : (
            <EmptyChart />
          )}
        </ChartPanel>
      </div>

      {/* Healthcare insights */}
      <h3 className="analytics-section-title">
        Healthcare Insights and Risk Analytics
      </h3>

      <div className="analytics-grid">
        <ChartPanel title="Risk Severity Distribution">
          {Object.keys(severity).length ? (
            <div className="analytics-chart doughnut-chart">
              <Doughnut
                data={severityChartData}
                options={chartOptions}
              />
            </div>
          ) : (
            <EmptyChart />
          )}
        </ChartPanel>

        <ChartPanel title="Risk Category Distribution">
          {Object.keys(riskCategories).length ? (
            <div className="analytics-chart doughnut-chart">
              <Doughnut
                data={riskCategoryChartData}
                options={chartOptions}
              />
            </div>
          ) : (
            <EmptyChart />
          )}
        </ChartPanel>
      </div>

      {/* Emergency analytics */}
      <div className="analytics-grid">
        <ChartPanel title="Risk Assessment Emergency Flags">
          <div className="analytics-metric-list">
            <p>
              Emergency detected:
              <strong>
                {healthcare?.risk_emergency_flags?.detected ?? 0}
              </strong>
            </p>

            <p>
              Not detected:
              <strong>
                {healthcare?.risk_emergency_flags?.not_detected ?? 0}
              </strong>
            </p>

            <p>
              Average available risk score:
              <strong>
                {healthcare?.risk_score_statistics?.average_score ?? 'N/A'}
              </strong>
            </p>
          </div>
        </ChartPanel>

        <ChartPanel title="Separate Emergency Assessments">
          <div className="analytics-metric-list">
            <p>
              Total emergency assessments:
              <strong>
                {healthcare?.total_emergency_assessments ?? 0}
              </strong>
            </p>

            <p>
              Emergency detected:
              <strong>
                {healthcare?.emergency_detected ?? 0}
              </strong>
            </p>

            <p>
              Emergency not detected:
              <strong>
                {healthcare?.emergency_not_detected ?? 0}
              </strong>
            </p>

            <p>
              Urgent level:
              <strong>
                {healthcare?.emergency_level_distribution?.URGENT ?? 0}
              </strong>
            </p>
          </div>
        </ChartPanel>
      </div>

      <p className="analytics-note">
        Risk assessment emergency flags and separate emergency
        assessments are independent measurements and are not combined.
      </p>

      {/* System performance */}
      <h3 className="analytics-section-title">
        System Performance Monitoring
      </h3>

      <div className="analytics-stats-grid">
        <StatCard
          title="Total Requests"
          value={metrics.total_requests}
        />

        <StatCard
          title="Successful Requests"
          value={metrics.successful_requests}
        />

        <StatCard
          title="Failed Requests"
          value={metrics.failed_requests}
        />

        <StatCard
          title="Average Response Time"
          value={
            metrics.average_response_time_ms != null
              ? `${metrics.average_response_time_ms} ms`
              : 'N/A'
          }
        />
      </div>

      {/* Endpoint performance table */}
      <ChartPanel title="Endpoint Response Time Statistics">
        {Object.keys(metrics.endpoint_statistics || {}).length ? (
          <div className="analytics-endpoint-table-wrapper">
            <table className="analytics-endpoint-table">
              <thead>
                <tr>
                  <th>Endpoint</th>
                  <th>Requests</th>
                  <th>Errors</th>
                  <th>Average Response Time</th>
                </tr>
              </thead>

              <tbody>
                {Object.entries(metrics.endpoint_statistics).map(
                  ([endpoint, details]) => (
                    <tr key={endpoint}>
                      <td>{endpoint}</td>
                      <td>{details.requests}</td>
                      <td>{details.errors}</td>
                      <td>
                        {details.average_response_time_ms} ms
                      </td>
                    </tr>
                  )
                )}
              </tbody>
            </table>
          </div>
        ) : (
          <EmptyChart />
        )}
      </ChartPanel>

      <p className="analytics-note">
        Performance metrics are collected in memory for the current
        backend process and reset when the backend restarts.
        Dashboard load time and concurrent-load benchmarking are
        not measured by this endpoint.
      </p>

    </div>
  );
}

export default AdminAnalytics;
