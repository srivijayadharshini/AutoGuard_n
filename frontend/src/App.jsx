import { useCallback, useEffect, useMemo, useState } from 'react'
import './App.css'

const API = '/api/v1'

async function apiGet(path) {
  const response = await fetch(`${API}${path}`)
  if (!response.ok) throw new Error(`API error ${response.status}: ${path}`)
  return response.json()
}

function Metric({ label, value, detail, tone = '' }) {
  return (
    <article className="metric-card">
      <span className="metric-label">{label}</span>
      <strong className={`metric-value ${tone}`}>{value}</strong>
      <span className="metric-detail">{detail}</span>
    </article>
  )
}

function StatusPill({ value }) {
  const normalized = String(value || 'unknown').toLowerCase()
  const label = String(value || 'Unknown')
    .replace(/_/g, ' ')
    .replace(/\b\w/g, (char) => char.toUpperCase())
  return <span className={`status-pill ${normalized}`}>{label}</span>
}

function EmptyState({ children }) {
  return <div className="empty-state">{children}</div>
}

function App() {
  const [section, setSection] = useState('Overview')
  const [vehicles, setVehicles] = useState([])
  const [owners, setOwners] = useState([])
  const [centres, setCentres] = useState([])
  const [appointments, setAppointments] = useState([])
  const [telemetry, setTelemetry] = useState({})
  const [faults, setFaults] = useState({})
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [lastUpdated, setLastUpdated] = useState(null)
  const [selectedVehicle, setSelectedVehicle] = useState('')

  const refresh = useCallback(async () => {
    setError('')
    try {
      const [vehicleData, ownerData, centreData, appointmentData] = await Promise.all([
        apiGet('/vehicles/'),
        apiGet('/owners/'),
        apiGet('/service-centres/'),
        apiGet('/appointments/'),
      ])

      setVehicles(vehicleData)
      setOwners(ownerData)
      setCentres(centreData)
      setAppointments(appointmentData)

      const readings = {}
      const activeFaults = {}

      await Promise.all(vehicleData.map(async (vehicle) => {
        const [readingResult, faultResult] = await Promise.allSettled([
          apiGet(`/telemetry/vehicle/${vehicle.id}/latest`),
          apiGet(`/faults/vehicle/${vehicle.id}/active`),
        ])

        readings[vehicle.id] =
          readingResult.status === 'fulfilled' ? readingResult.value : null
        activeFaults[vehicle.id] =
          faultResult.status === 'fulfilled' ? faultResult.value : []
      }))

      setTelemetry(readings)
      setFaults(activeFaults)
      setLastUpdated(new Date())
    } catch (err) {
      setError(err.message || 'Unable to connect to AutoGuard API.')
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    refresh()
    const timer = window.setInterval(refresh, 30000)
    return () => window.clearInterval(timer)
  }, [refresh])

  useEffect(() => {
    if (vehicles.length && !selectedVehicle) {
      setSelectedVehicle(String(vehicles[0].id))
    }
  }, [vehicles, selectedVehicle])

  const activeFaultList = useMemo(
    () => Object.values(faults).flat(),
    [faults],
  )

  const selected = vehicles.find(
    (vehicle) => String(vehicle.id) === selectedVehicle,
  )
  const selectedTelemetry = selected ? telemetry[selected.id] : null
  const selectedFaults = selected ? faults[selected.id] || [] : []

  const navItems = [
    { label: 'Overview', icon: 'OV', group: 'WORKSPACE' },
    { label: 'Fleet Monitoring', icon: 'FL', group: 'WORKSPACE' },
    { label: 'Fault Detection', icon: 'FD', group: 'WORKSPACE' },
    { label: 'Appointments', icon: 'AP', group: 'SERVICE' },
    { label: 'Repair & Feedback', icon: 'RF', group: 'SERVICE' },
    { label: 'Manufacturing Insights', icon: 'MI', group: 'INTELLIGENCE' },
  ]

  function renderOverview() {
    return (
      <>
        <div className="welcome-row">
          <div>
            <div className="eyebrow">FLEET INTELLIGENCE</div>
            <h2>Dashboard overview</h2>
            <p className="muted">Monitor vehicle health, detect anomalies and coordinate proactive service.</p>
          </div>
          <button className="secondary-button" onClick={refresh}>Refresh data</button>
        </div>

        <div className="metric-grid">
          <Metric label="REGISTERED VEHICLES" value={vehicles.length} detail="Vehicles in fleet" />
          <Metric label="REGISTERED OWNERS" value={owners.length} detail="Owner records" />
          <Metric label="SERVICE CENTRES" value={centres.length} detail="Registered centres" />
          <Metric label="ACTIVE FAULT EVENTS" value={activeFaultList.length} detail="From active-fault API" tone={activeFaultList.length ? 'warning-text' : ''} />
        </div>

        <div className="content-grid">
          <section className="panel fleet-panel">
            <div className="panel-heading">
              <div>
                <h3>Fleet health monitoring</h3>
                <p className="muted">Latest available telemetry for registered vehicles</p>
              </div>
              <button className="text-button" onClick={() => setSection('Fleet Monitoring')}>View fleet</button>
            </div>
            {vehicles.length === 0 ? <EmptyState>No vehicles registered yet.</EmptyState> : (
              <div className="table-wrap">
                <table>
                  <thead><tr><th>VEHICLE</th><th>REGISTRATION</th><th>ENGINE TEMP.</th><th>BATTERY</th><th>FAULTS</th></tr></thead>
                  <tbody>
                    {vehicles.map((vehicle) => {
                      const reading = telemetry[vehicle.id]
                      const vehicleFaults = faults[vehicle.id] || []
                      return (
                        <tr key={vehicle.id}>
                          <td><strong>{vehicle.manufacturer} {vehicle.model_name}</strong><small>{vehicle.manufacturing_year} ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Â ÃƒÂ¢Ã¢â€šÂ¬Ã¢â€žÂ¢ÃƒÆ’Ã†â€™ÃƒÂ¢Ã¢â€šÂ¬Ã‚Â ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬ÃƒÂ¢Ã¢â‚¬Å¾Ã‚Â¢ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬Ãƒâ€¦Ã‚Â¡ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã†â€™ÃƒÂ¢Ã¢â€šÂ¬Ã‚Â¦ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¡ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Â ÃƒÂ¢Ã¢â€šÂ¬Ã¢â€žÂ¢ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã¢â‚¬Â¦Ãƒâ€šÃ‚Â¡ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬Ãƒâ€¦Ã‚Â¡ÃƒÆ’Ã†â€™ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â· {vehicle.fuel_type}</small></td>
                          <td>{vehicle.registration_number}</td>
                          <td>{reading?.engine_temperature != null ? <span className={reading.engine_temperature > 110 ? 'warning-text' : ''}>{reading.engine_temperature} ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Â ÃƒÂ¢Ã¢â€šÂ¬Ã¢â€žÂ¢ÃƒÆ’Ã†â€™ÃƒÂ¢Ã¢â€šÂ¬Ã‚Â ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬ÃƒÂ¢Ã¢â‚¬Å¾Ã‚Â¢ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬Ãƒâ€¦Ã‚Â¡ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã†â€™ÃƒÂ¢Ã¢â€šÂ¬Ã‚Â¦ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¡ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Â ÃƒÂ¢Ã¢â€šÂ¬Ã¢â€žÂ¢ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã¢â‚¬Â¦Ãƒâ€šÃ‚Â¡ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬Ãƒâ€¦Ã‚Â¡ÃƒÆ’Ã†â€™ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â°C</span> : '-'}</td>
                          <td>{reading?.battery_voltage != null ? `${reading.battery_voltage} V` : '-'}</td>
                          <td><StatusPill value={`${vehicleFaults.length} active`} /></td>
                        </tr>
                      )
                    })}
                  </tbody>
                </table>
              </div>
            )}
          </section>

          <section className="panel activity-panel">
            <div className="panel-heading">
              <div><h3>System status</h3><p className="muted">Connected platform resources</p></div>
              <span className="live-dot">LIVE</span>
            </div>
            <div className="resource-row"><span>Vehicle registry</span><StatusPill value="Connected" /></div>
            <div className="resource-row"><span>Owner registry</span><StatusPill value="Connected" /></div>
            <div className="resource-row"><span>Telemetry service</span><StatusPill value="Connected" /></div>
            <div className="resource-row"><span>Fault detection API</span><StatusPill value="Connected" /></div>
            <div className="resource-row"><span>Service centre registry</span><StatusPill value="Connected" /></div>
          </section>
        </div>

        <section className="panel">
          <div className="panel-heading">
            <div><h3>Recent fault events</h3><p className="muted">Events currently returned by the active-fault endpoints</p></div>
            <button className="text-button" onClick={() => setSection('Fault Detection')}>All faults</button>
          </div>
          {activeFaultList.length === 0 ? <EmptyState>No active fault events were returned by the API. This does not mean every telemetry reading is normal.</EmptyState> : (
            <div className="table-wrap">
              <table>
                <thead><tr><th>FAULT</th><th>VEHICLE ID</th><th>SEVERITY</th><th>RISK SCORE</th><th>STATUS</th></tr></thead>
                <tbody>{activeFaultList.map((fault) => <tr key={fault.id}><td><strong>{fault.fault_title}</strong><small>{fault.fault_code}</small></td><td>#{fault.vehicle_id}</td><td><StatusPill value={fault.severity} /></td><td>{fault.risk_score ?? '-'}</td><td>{fault.status}</td></tr>)}</tbody>
              </table>
            </div>
          )}
        </section>
      </>
    )
  }

  function renderFleet() {
    return (
      <>
        <div className="welcome-row"><div><div className="eyebrow">VEHICLE TELEMATICS</div><h2>Fleet monitoring</h2><p className="muted">Vehicle registry and latest telemetry received by AutoGuard.</p></div><button className="secondary-button" onClick={refresh}>Refresh data</button></div>
        <section className="panel">
          <div className="panel-heading"><div><h3>Vehicle registry</h3><p className="muted">{vehicles.length} registered vehicles</p></div></div>
          {vehicles.length === 0 ? <EmptyState>No registered vehicles.</EmptyState> : <div className="table-wrap"><table><thead><tr><th>VEHICLE</th><th>REGISTRATION</th><th>VIN</th><th>YEAR</th><th>FUEL</th></tr></thead><tbody>{vehicles.map((v) => <tr key={v.id}><td><strong>{v.manufacturer} {v.model_name}</strong><small>Vehicle #{v.id}</small></td><td>{v.registration_number}</td><td>{v.vin}</td><td>{v.manufacturing_year}</td><td>{v.fuel_type}</td></tr>)}</tbody></table></div>}
        </section>
        <section className="panel">
          <div className="panel-heading"><div><h3>Telemetry details</h3><p className="muted">Select a vehicle to inspect its latest reading.</p></div><select value={selectedVehicle} onChange={(e) => setSelectedVehicle(e.target.value)}>{vehicles.map((v) => <option key={v.id} value={v.id}>{v.registration_number}</option>)}</select></div>
          {!selectedTelemetry ? <EmptyState>No telemetry reading is available for this vehicle.</EmptyState> : <>
            <div className="telemetry-grid">
              <Metric label="ENGINE TEMPERATURE" value={selectedTelemetry.engine_temperature == null ? '-' : `${selectedTelemetry.engine_temperature} ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Â ÃƒÂ¢Ã¢â€šÂ¬Ã¢â€žÂ¢ÃƒÆ’Ã†â€™ÃƒÂ¢Ã¢â€šÂ¬Ã‚Â ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬ÃƒÂ¢Ã¢â‚¬Å¾Ã‚Â¢ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬Ãƒâ€¦Ã‚Â¡ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã†â€™ÃƒÂ¢Ã¢â€šÂ¬Ã‚Â¦ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¡ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Â ÃƒÂ¢Ã¢â€šÂ¬Ã¢â€žÂ¢ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã¢â‚¬Â¦Ãƒâ€šÃ‚Â¡ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬Ãƒâ€¦Ã‚Â¡ÃƒÆ’Ã†â€™ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â°C`} detail="Latest recorded value" tone={selectedTelemetry.engine_temperature > 110 ? 'warning-text' : ''} />
              <Metric label="VIBRATION LEVEL" value={selectedTelemetry.vibration_level ?? '-'} detail="Latest recorded value" />
              <Metric label="BATTERY VOLTAGE" value={selectedTelemetry.battery_voltage == null ? '-' : `${selectedTelemetry.battery_voltage} V`} detail="Latest recorded value" />
              <Metric label="ENGINE RPM" value={selectedTelemetry.engine_rpm ?? '-'} detail="Revolutions per minute" />
              <Metric label="VEHICLE SPEED" value={selectedTelemetry.vehicle_speed == null ? '-' : `${selectedTelemetry.vehicle_speed} km/h`} detail="Latest recorded value" />
              <Metric label="ODOMETER" value={selectedTelemetry.odometer_reading == null ? '-' : `${selectedTelemetry.odometer_reading} km`} detail="Recorded distance" />
            </div>
            <p className="telemetry-meta">Source: {selectedTelemetry.source} ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Â ÃƒÂ¢Ã¢â€šÂ¬Ã¢â€žÂ¢ÃƒÆ’Ã†â€™ÃƒÂ¢Ã¢â€šÂ¬Ã‚Â ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬ÃƒÂ¢Ã¢â‚¬Å¾Ã‚Â¢ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬Ãƒâ€¦Ã‚Â¡ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã†â€™ÃƒÂ¢Ã¢â€šÂ¬Ã‚Â¦ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¡ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Â ÃƒÂ¢Ã¢â€šÂ¬Ã¢â€žÂ¢ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã¢â‚¬Â¦Ãƒâ€šÃ‚Â¡ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬Ãƒâ€¦Ã‚Â¡ÃƒÆ’Ã†â€™ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â· Recorded: {new Date(selectedTelemetry.recorded_at).toLocaleString()}</p>
            {selectedTelemetry.engine_temperature > 110 && <div className="notice warning-notice"><strong>Temperature threshold exceeded.</strong> The latest reading is above the configured 110 ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Â ÃƒÂ¢Ã¢â€šÂ¬Ã¢â€žÂ¢ÃƒÆ’Ã†â€™ÃƒÂ¢Ã¢â€šÂ¬Ã‚Â ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬ÃƒÂ¢Ã¢â‚¬Å¾Ã‚Â¢ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬Ãƒâ€¦Ã‚Â¡ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã†â€™ÃƒÂ¢Ã¢â€šÂ¬Ã‚Â¦ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¡ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Â ÃƒÂ¢Ã¢â€šÂ¬Ã¢â€žÂ¢ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã¢â‚¬Â¦Ãƒâ€šÃ‚Â¡ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬Ãƒâ€¦Ã‚Â¡ÃƒÆ’Ã†â€™ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â°C threshold. Check the fault history and diagnostic assessment.</div>}
          </>}
        </section>
      </>
    )
  }

  function renderFaults() {
    return (
      <>
        <div className="welcome-row"><div><div className="eyebrow">ANOMALY MANAGEMENT</div><h2>Fault detection</h2><p className="muted">Active fault events reported by the AutoGuard fault service.</p></div><button className="secondary-button" onClick={refresh}>Refresh data</button></div>
        <div className="metric-grid"><Metric label="ACTIVE EVENTS" value={activeFaultList.length} detail="Across registered vehicles" /><Metric label="HIGH / CRITICAL" value={activeFaultList.filter((f) => ['high', 'critical'].includes(String(f.severity).toLowerCase())).length} detail="Based on event severity" tone="warning-text" /><Metric label="TOTAL OCCURRENCES" value={activeFaultList.reduce((sum, f) => sum + (f.occurrence_count || 0), 0)} detail="For currently active events" /></div>
        <section className="panel"><div className="panel-heading"><div><h3>Active fault register</h3><p className="muted">Detailed event information from the backend</p></div></div>
          {activeFaultList.length === 0 ? <EmptyState>No active faults are currently returned by the API. Telemetry threshold warnings are shown separately in Fleet Monitoring.</EmptyState> : <div className="table-wrap"><table><thead><tr><th>FAULT</th><th>VEHICLE</th><th>SEVERITY</th><th>RISK</th><th>OCCURRENCES</th><th>STATUS</th></tr></thead><tbody>{activeFaultList.map((f) => <tr key={f.id}><td><strong>{f.fault_title}</strong><small>{f.fault_code}</small></td><td>#{f.vehicle_id}</td><td><StatusPill value={f.severity} /></td><td>{f.risk_score ?? '-'}</td><td>{f.occurrence_count}</td><td>{f.status}</td></tr>)}</tbody></table></div>}
        </section>
      </>
    )
  }

  function renderDirectory(title, description, rows, columns) {
    return (
      <>
        <div className="welcome-row"><div><div className="eyebrow">AUTOGUARD DIRECTORY</div><h2>{title}</h2><p className="muted">{description}</p></div><button className="secondary-button" onClick={refresh}>Refresh data</button></div>
        <section className="panel">
          <div className="panel-heading"><div><h3>{title}</h3><p className="muted">{rows.length} records</p></div></div>
          {rows.length === 0 ? <EmptyState>No records available.</EmptyState> : <div className="table-wrap"><table><thead><tr>{columns.map((c) => <th key={c.label}>{c.label}</th>)}</tr></thead><tbody>{rows.map((row) => <tr key={row.id}>{columns.map((c) => <td key={c.label}>{c.render(row)}</td>)}</tr>)}</tbody></table></div>}
        </section>
      </>
    )
  }

  function renderSection() {
    if (section === 'Overview') return renderOverview()
    if (section === 'Fleet Monitoring') return renderFleet()
    if (section === 'Fault Detection') return renderFaults()
    if (section === 'Appointments') return renderDirectory(
      'Appointments',
      'Track owner decisions, service-centre responses and scheduled appointments.',
      appointments,
      [
        { label: 'ID', render: (row) => `#${row.id}` },
        { label: 'VEHICLE', render: (row) => vehicles.find((v) => v.id === row.vehicle_id)?.registration_number || `Vehicle #${row.vehicle_id}` },
        { label: 'OWNER', render: (row) => owners.find((o) => o.id === row.owner_id)?.full_name || `Owner #${row.owner_id}` },
        { label: 'SERVICE CENTRE', render: (row) => centres.find((c) => c.id === row.service_centre_id)?.centre_name || `Centre #${row.service_centre_id}` },
        { label: 'PROPOSED DATE', render: (row) => row.proposed_datetime ? new Date(row.proposed_datetime).toLocaleString() : '-' },
        { label: 'OWNER DECISION', render: (row) => <StatusPill value={row.owner_response || 'Pending'} /> },
        { label: 'CENTRE DECISION', render: (row) => <StatusPill value={row.service_centre_response || 'Pending'} /> },
        { label: 'STATUS', render: (row) => <StatusPill value={row.status} /> },
      ],
    )
    if (section === 'Repair & Feedback') return renderDirectory('Repair & Feedback', 'Repair records require an appointment or vehicle identifier.', [], [])
    if (section === 'Manufacturing Insights') return renderDirectory('Manufacturing Insights', 'Manufacturing insights can be retrieved by RCA or CAPA identifier.', [], [])
    return renderDirectory('Owners & Service Centres', 'Registered owners and service locations.', [], [])
  }

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand"><div className="brand-mark">A</div><div><strong>AutoGuard</strong><small>INTELLIGENT FLEET AI</small></div></div>
        <div className="nav-caption">PLATFORM</div>
        {navItems.map((item, index) => (
          <div key={item.label}>
            {(index === 0 || navItems[index - 1].group !== item.group) && <div className="nav-caption group-caption">{item.group}</div>}
            <button className={`nav-item ${section === item.label ? 'selected' : ''}`} onClick={() => setSection(item.label)}><span className="nav-icon">{item.icon}</span>{item.label}</button>
          </div>
        ))}
        <div className="sidebar-bottom"><div className="system-indicator"><span className="green-dot" /> Backend connection</div><small>AutoGuard ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Â ÃƒÂ¢Ã¢â€šÂ¬Ã¢â€žÂ¢ÃƒÆ’Ã†â€™ÃƒÂ¢Ã¢â€šÂ¬Ã‚Â ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬ÃƒÂ¢Ã¢â‚¬Å¾Ã‚Â¢ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬Ãƒâ€¦Ã‚Â¡ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã†â€™ÃƒÂ¢Ã¢â€šÂ¬Ã‚Â¦ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¡ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Â ÃƒÂ¢Ã¢â€šÂ¬Ã¢â€žÂ¢ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã¢â‚¬Â¦Ãƒâ€šÃ‚Â¡ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬Ãƒâ€¦Ã‚Â¡ÃƒÆ’Ã†â€™ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â· Predictive Maintenance</small></div>
      </aside>

      <main className="main-area">
        <header className="topbar"><div className="breadcrumb">AutoGuard <span>/</span> {section}</div><div className="topbar-right"><span className="environment-tag">LOCAL ENVIRONMENT</span><div className="avatar">AG</div></div></header>
        <div className="page-content">
          {error && <div className="notice error-notice"><strong>API connection issue:</strong> {error} <button onClick={refresh}>Retry</button></div>}
          {loading ? <div className="loading-state"><div className="spinner" />Loading live AutoGuard data...</div> : renderSection()}
          <footer className="page-footer"><span>AutoGuard ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Â ÃƒÂ¢Ã¢â€šÂ¬Ã¢â€žÂ¢ÃƒÆ’Ã†â€™ÃƒÂ¢Ã¢â€šÂ¬Ã‚Â ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬ÃƒÂ¢Ã¢â‚¬Å¾Ã‚Â¢ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬Ãƒâ€¦Ã‚Â¡ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã†â€™ÃƒÂ¢Ã¢â€šÂ¬Ã‚Â¦ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¡ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Â ÃƒÂ¢Ã¢â€šÂ¬Ã¢â€žÂ¢ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã¢â‚¬Â¦Ãƒâ€šÃ‚Â¡ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬Ãƒâ€¦Ã‚Â¡ÃƒÆ’Ã†â€™ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â· Agentic Predictive Maintenance Platform</span><span>{lastUpdated ? `Last refreshed ${lastUpdated.toLocaleTimeString()}` : 'Waiting for API data'}</span></footer>
        </div>
      </main>
    </div>
  )
}

export default App
