/* ============================================================
   CARBONSHIFT - COMPLETE DASHBOARD JAVASCRIPT
============================================================ */

const charts = {};

const $ = id =>
    document.getElementById(id);


/* ============================================================
   UTILITY
============================================================ */

function setText(id, value) {

    const element = $(id);

    if (element) {
        element.textContent =
            value ?? "--";
    }
}


function escapeHtml(value) {

    return String(value ?? "")
        .replaceAll("&", "&amp;")
        .replaceAll("<", "&lt;")
        .replaceAll(">", "&gt;")
        .replaceAll('"', "&quot;")
        .replaceAll("'", "&#039;");
}


async function api(url, options = {}) {

    const response =
        await fetch(url, options);

    const text =
        await response.text();

    let data = {};

    try {

        data =
            text
                ? JSON.parse(text)
                : {};

    } catch {

        data = {
            raw: text
        };

    }

    if (!response.ok) {

        throw new Error(
            data.detail ||
            data.message ||
            data.raw ||
            `HTTP ${response.status}`
        );

    }

    return data;
}


/* ============================================================
   NAVIGATION
============================================================ */

const TITLES = {

    dashboard: [
        "Dashboard",
        "Intelligent carbon-aware cloud workload management"
    ],

    forecast: [
        "Carbon Forecast",
        "Monitor predicted carbon emissions"
    ],

    analytics: [
        "Analytics",
        "CarbonShift environmental and workload analytics"
    ],

    scheduler: [
        "Intelligent Scheduler",
        "Carbon + Cost + Deadline optimization"
    ],

    datacenters: [
        "Data Centers",
        "Regional cloud environmental information"
    ],

    cost: [
        "Cost Analysis",
        "Compare cloud execution costs"
    ],

    upload: [
        "Data Upload",
        "Automatically analyze uploaded CSV datasets"
    ],

    insights: [
        "ML Insights",
        "Machine learning model evaluation"
    ],

    reports: [
        "Reports",
        "CarbonShift sustainability report"
    ],

    settings: [
        "Settings",
        "CarbonShift application configuration"
    ]

};


function showSection(
    sectionId,
    updateHash = true
) {

    if (!TITLES[sectionId]) {
        sectionId = "dashboard";
    }


    document
        .querySelectorAll(".page-section")
        .forEach(section => {

            section.classList.toggle(
                "active-section",
                section.id === sectionId
            );

        });


    document
        .querySelectorAll(".nav-item")
        .forEach(item => {

            item.classList.toggle(
                "active",
                item.dataset.section === sectionId
            );

        });


    setText(
        "pageTitle",
        TITLES[sectionId][0]
    );

    setText(
        "pageSubtitle",
        TITLES[sectionId][1]
    );


    if (updateHash) {

        history.replaceState(
            null,
            "",
            "#" + sectionId
        );

    }


    if (sectionId === "analytics")
        loadAnalytics();

    if (sectionId === "forecast")
        loadForecast();

    if (sectionId === "datacenters")
        loadDatacenters();

    if (sectionId === "cost")
        loadCostAnalysis();

    if (sectionId === "insights")
        loadMLInsights();

    if (sectionId === "reports")
        loadReport();

    if (sectionId === "settings")
        loadSettings();

}


function setupNavigation() {

    document
        .querySelectorAll(".nav-item")
        .forEach(item => {

            item.addEventListener(
                "click",
                event => {

                    event.preventDefault();

                    showSection(
                        item.dataset.section
                    );

                }
            );

        });


    const hash =
        location.hash
            .replace("#", "");

    showSection(
        TITLES[hash]
            ? hash
            : "dashboard",
        false
    );

}


/* ============================================================
   HEALTH
============================================================ */

async function checkHealth() {

    try {

        const data =
            await api("/health");

        setText(
            "apiStatusText",
            data.model_loaded
                ? "API + ML Online"
                : "API Online / ML unavailable"
        );

    } catch (error) {

        setText(
            "apiStatusText",
            "API Offline"
        );

        console.error(error);

    }

}


/* ============================================================
   TASK DATA
============================================================ */

function getTaskData() {

    return {

        cpu_required_percent:
            Number(
                $("cpu")?.value || 60
            ),

        memory_required_percent:
            Number(
                $("memory")?.value || 50
            ),

        storage_required_gb:
            Number(
                $("storage")?.value || 20
            ),

        duration_minutes:
            Number(
                $("duration")?.value || 30
            ),

        priority:
            Number(
                $("priority")?.value || 2
            ),

        deadline_minutes:
            Number(
                $("deadline")?.value || 60
            ),

        power_watts:
            Number(
                $("power")?.value || 250
            ),

        carbon_intensity_gco2_kwh:
            Number(
                $("carbonIntensity")?.value || 400
            ),

        renewable_percentage:
            Number(
                $("renewable")?.value || 30
            ),

        pue:
            Number(
                $("pue")?.value || 1.3
            )

    };

}


function validTask(task) {

    return (
        Object.values(task)
            .every(Number.isFinite)
        &&
        task.cpu_required_percent >= 0
        &&
        task.cpu_required_percent <= 100
        &&
        task.memory_required_percent >= 0
        &&
        task.memory_required_percent <= 100
        &&
        task.storage_required_gb >= 0
        &&
        task.duration_minutes > 0
        &&
        task.deadline_minutes > 0
        &&
        task.power_watts > 0
        &&
        task.carbon_intensity_gco2_kwh >= 0
        &&
        task.renewable_percentage >= 0
        &&
        task.renewable_percentage <= 100
        &&
        task.pue >= 1
    );

}


/* ============================================================
   PREDICT CARBON
============================================================ */

async function predictCarbon() {

    const task =
        getTaskData();

    if (!validTask(task)) {

        setText(
            "result",
            "Please enter valid workload values."
        );

        return;

    }


    setText(
        "result",
        "Predicting carbon..."
    );


    try {

        const data =
            await api(
                "/predict-carbon",
                {

                    method: "POST",

                    headers: {
                        "Content-Type":
                            "application/json"
                    },

                    body:
                        JSON.stringify(task)

                }
            );


        const carbon =
            Number(
                data.predicted_carbon_gco2
            );


        setText(
            "carbonValue",
            carbon.toFixed(2)
        );


        setText(
            "durationValue",
            task.duration_minutes
        );


        setText(
            "statusValue",
            data.deadline_feasible
                ? "Feasible"
                : "Not Feasible"
        );


        setText(
            "result",
            `Predicted Carbon: ${carbon.toFixed(2)} gCO₂`
        );


    } catch (error) {

        setText(
            "result",
            "Prediction failed: " +
            error.message
        );

    }

}


/* ============================================================
   SCHEDULER
============================================================ */

async function scheduleTask() {

    const task =
        getTaskData();


    if (!validTask(task)) {

        setText(
            "result",
            "Please enter valid workload values."
        );

        return;

    }


    setText(
        "result",
        "Finding best schedule..."
    );


    try {

        const data =
            await api(
                "/schedule-task",
                {

                    method: "POST",

                    headers: {
                        "Content-Type":
                            "application/json"
                    },

                    body:
                        JSON.stringify(task)

                }
            );


        displayScheduler(
            data
        );


        setText(
            "result",
            "Best schedule generated successfully."
        );


    } catch (error) {

        setText(
            "result",
            "Scheduling failed: " +
            error.message
        );

    }

}


function displayScheduler(data) {

    const r =
        data.recommendation;


    if (!r) return;


    setText(
        "schedulerRegion",
        r.region_name
    );

    setText(
        "schedulerDataCenter",
        r.data_center
    );

    setText(
        "schedulerInstance",
        r.instance_type
    );

    setText(
        "schedulerCarbon",
        r.predicted_carbon_gco2 +
        " gCO₂"
    );

    setText(
        "schedulerCost",
        "$" +
        Number(
            r.estimated_cost_usd
        ).toFixed(4)
    );

    setText(
        "schedulerRenewable",
        r.renewable_percentage +
        "%"
    );

    setText(
        "schedulerIntensity",
        r.carbon_intensity +
        " gCO₂/kWh"
    );

    setText(
        "schedulerDeadline",
        r.deadline_feasible
            ? "Feasible"
            : "Not Feasible"
    );


    const why =
        $("whySchedule");


    if (why) {

        why.innerHTML = `

            <h3>
                💡 Why this schedule?
            </h3>

            <ul>

                ${
                    (r.why_this_schedule || [])
                    .map(
                        reason =>
                            `<li>
                                ${escapeHtml(reason)}
                             </li>`
                    )
                    .join("")
                }

            </ul>

            <p>
                Potential carbon difference:
                <strong>
                    ${Number(
                        r.potential_carbon_difference_gco2
                    ).toFixed(2)}
                    gCO₂
                </strong>
            </p>

        `;

    }


    const full =
        $("schedulerFullResult");


    if (full) {

        full.innerHTML = `

            <h3>
                🌱 ${escapeHtml(
                    r.region_name
                )}
            </h3>

            <p>
                <strong>Data Center:</strong>
                ${escapeHtml(
                    r.data_center
                )}
            </p>

            <p>
                <strong>Instance:</strong>
                ${escapeHtml(
                    r.instance_type
                )}
            </p>

            <p>
                <strong>Predicted Carbon:</strong>
                ${r.predicted_carbon_gco2}
                gCO₂
            </p>

            <p>
                <strong>Estimated Cost:</strong>
                $${Number(
                    r.estimated_cost_usd
                ).toFixed(4)}
            </p>

            <div class="why-box">

                <h3>
                    💡 Why this schedule?
                </h3>

                <ul>

                    ${
                        (r.why_this_schedule || [])
                        .map(
                            reason =>
                                `<li>${escapeHtml(reason)}</li>`
                        )
                        .join("")
                    }

                </ul>

            </div>

        `;

    }

}


/* ============================================================
   CHART HELPER
============================================================ */

function createChart(
    id,
    config
) {

    const canvas =
        $(id);

    if (!canvas) return;


    if (charts[id]) {

        charts[id].destroy();

    }


    charts[id] =
        new Chart(
            canvas,
            config
        );

}


/* ============================================================
   ANALYTICS
============================================================ */

async function loadAnalytics() {

    try {

        const data =
            await api(
                "/analytics"
            );


        const k =
            data.kpis;


        setText(
            "analyticsTasks",
            k.total_tasks
        );

        setText(
            "analyticsCarbon",
            k.average_carbon
        );

        setText(
            "analyticsEnergy",
            k.average_energy
        );

        setText(
            "analyticsRenewable",
            k.average_renewable
        );

        setText(
            "analyticsHighCarbon",
            k.high_carbon_tasks
        );

        setText(
            "analyticsThreshold",
            k.carbon_threshold_75
        );

        setText(
            "dashboardThreshold",
            k.carbon_threshold_75
        );


        renderHighCarbon(
            data.high_carbon_tasks,
            "dashboardHighCarbonTable"
        );

        renderHighCarbon(
            data.high_carbon_tasks,
            "analyticsHighCarbonTable"
        );


        createChart(
            "carbonTrendChart",
            {

                type: "line",

                data: {

                    labels:
                        data.carbon_trend
                        .map(
                            x => x.date
                        ),

                    datasets: [{

                        label:
                            "Average Carbon",

                        data:
                            data.carbon_trend
                            .map(
                                x => x.carbon
                            ),

                        tension:
                            0.3,

                        fill:
                            false

                    }]

                },

                options: {

                    responsive: true,

                    maintainAspectRatio:
                        false,

                    plugins: {

                        legend: {
                            display: true
                        }

                    }

                }

            }
        );


        createChart(
            "regionCarbonChart",
            {

                type: "bar",

                data: {

                    labels:
                        data.carbon_by_region
                        .map(
                            x => x.region
                        ),

                    datasets: [{

                        label:
                            "Carbon gCO₂",

                        data:
                            data.carbon_by_region
                            .map(
                                x => x.carbon
                            )

                    }]

                },

                options: {

                    responsive: true,

                    maintainAspectRatio:
                        false

                }

            }
        );


        createChart(
            "energyRegionChart",
            {

                type: "bar",

                data: {

                    labels:
                        data.energy_by_region
                        .map(
                            x => x.region
                        ),

                    datasets: [{

                        label:
                            "Energy kWh",

                        data:
                            data.energy_by_region
                            .map(
                                x => x.energy
                            )

                    }]

                },

                options: {

                    responsive: true,

                    maintainAspectRatio:
                        false

                }

            }
        );


        createChart(
            "renewableRegionChart",
            {

                type: "bar",

                data: {

                    labels:
                        data.renewable_by_region
                        .map(
                            x => x.region
                        ),

                    datasets: [{

                        label:
                            "Renewable %",

                        data:
                            data.renewable_by_region
                            .map(
                                x => x.renewable
                            )

                    }]

                },

                options: {

                    responsive: true,

                    maintainAspectRatio:
                        false,

                    scales: {

                        y: {
                            beginAtZero: true,
                            max: 100
                        }

                    }

                }

            }
        );


    } catch (error) {

        console.error(
            "Analytics:",
            error
        );

    }

}


function renderHighCarbon(
    rows,
    tableId
) {

    const table =
        $(tableId);

    if (!table) return;


    if (!rows || rows.length === 0) {

        table.innerHTML = `
            <tr>
                <td colspan="4">
                    No high-carbon tasks found.
                </td>
            </tr>
        `;

        return;
    }


    table.innerHTML =
        rows.map(
            row => `

                <tr>

                    <td>
                        ${escapeHtml(
                            row.task_id
                        )}
                    </td>

                    <td>
                        ${row.carbon}
                        gCO₂
                    </td>

                    <td>
                        ${escapeHtml(
                            row.region
                        )}
                    </td>

                    <td>
                        ${row.duration ?? "-"}
                        min
                    </td>

                </tr>

            `
        ).join("");

}


/* ============================================================
   FORECAST
============================================================ */

async function loadForecast() {

    try {

        const data =
            await api(
                "/forecast?days=7"
            );


        createChart(
            "forecastChart",
            {

                type: "line",

                data: {

                    labels:
                        [
                            ...data.historical,
                            ...data.forecast
                        ]
                        .map(
                            x => x.date
                        ),

                    datasets: [

                        {

                            label:
                                "Historical",

                            data:
                                [
                                    ...data.historical
                                ]
                                .map(
                                    x => x.carbon
                                ),

                            tension:
                                0.3

                        },

                        {

                            label:
                                "7-Day Forecast",

                            data:
                                [
                                    ...Array(
                                        data.historical.length
                                    )
                                    .fill(null),

                                    ...data.forecast
                                ]
                                .map(
                                    x =>
                                        x
                                            ? x.carbon
                                            : null
                                ),

                            borderDash:
                                [6, 5],

                            tension:
                                0.3

                        }

                    ]

                },

                options: {

                    responsive: true,

                    maintainAspectRatio:
                        false

                }

            }
        );


        const table =
            $("forecastTable");


        if (table) {

            table.innerHTML =
                data.forecast
                .map(
                    row => `

                        <tr>

                            <td>
                                ${row.date}
                            </td>

                            <td>
                                ${row.carbon}
                                gCO₂
                            </td>

                        </tr>

                    `
                )
                .join("");

        }


    } catch (error) {

        console.error(
            "Forecast:",
            error
        );

    }

}


/* ============================================================
   DATA CENTERS
============================================================ */

async function loadDatacenters() {

    try {

        const response =
            await api(
                "/datacenters"
            );

        const rows =
            response.data || [];


        const table =
            $("datacenterTable");


        if (table) {

            table.innerHTML =
                rows.map(
                    row => `

                        <tr>

                            <td>
                                ${escapeHtml(
                                    row.region
                                )}
                            </td>

                            <td>
                                ${escapeHtml(
                                    row.data_center
                                )}
                            </td>

                            <td>
                                ${row.carbon_intensity}
                                gCO₂/kWh
                            </td>

                            <td>
                                ${row.renewable_percentage}%
                            </td>

                            <td>
                                ${row.pue}
                            </td>

                        </tr>

                    `
                )
                .join("");

        }


        const cards =
            $("datacenterCards");


        if (cards) {

            cards.innerHTML =
                rows.map(
                    row => `

                        <div class="dc-card">

                            <h3>
                                ${escapeHtml(
                                    row.region_code
                                )}
                            </h3>

                            <p>
                                Carbon:
                                ${row.carbon_intensity}
                                gCO₂/kWh
                            </p>

                            <p>
                                Renewable:
                                ${row.renewable_percentage}%
                            </p>

                            <p>
                                PUE:
                                ${row.pue}
                            </p>

                        </div>

                    `
                )
                .join("");

        }


        createChart(
            "datacenterChart",
            {

                type: "bar",

                data: {

                    labels:
                        rows.map(
                            row =>
                                row.region_code
                        ),

                    datasets: [

                        {

                            label:
                                "Carbon Intensity",

                            data:
                                rows.map(
                                    row =>
                                        row.carbon_intensity
                                )

                        },

                        {

                            label:
                                "Renewable %",

                            data:
                                rows.map(
                                    row =>
                                        row.renewable_percentage
                                )

                        }

                    ]

                },

                options: {

                    responsive: true,

                    maintainAspectRatio:
                        false

                }

            }
        );


    } catch (error) {

        console.error(
            "Data Centers:",
            error
        );

    }

}


/* ============================================================
   COST
============================================================ */

async function loadCostAnalysis() {

    try {

        const response =
            await api(
                "/cost-analysis"
            );

        const rows =
            response.data || [];


        const table =
            $("costTable");


        if (table) {

            table.innerHTML =
                rows.map(
                    row => `

                        <tr>

                            <td>
                                ${escapeHtml(
                                    row.region_name
                                )}
                            </td>

                            <td>
                                ${escapeHtml(
                                    row.instance_type
                                )}
                            </td>

                            <td>
                                $${Number(
                                    row.hourly_cost_usd
                                ).toFixed(4)}
                            </td>

                            <td>
                                $${Number(
                                    row.monthly_estimate_usd
                                ).toFixed(2)}
                            </td>

                            <td>
                                ${row.carbon_intensity}
                            </td>

                            <td>
                                ${row.renewable_percentage}%
                            </td>

                        </tr>

                    `
                )
                .join("");

        }


        const chartRows =
            rows.slice(0, 10);


        createChart(
            "costChart",
            {

                type: "bar",

                data: {

                    labels:
                        chartRows.map(
                            row =>
                                `${row.region_code} ${row.instance_type}`
                        ),

                    datasets: [{

                        label:
                            "Hourly Cost USD",

                        data:
                            chartRows.map(
                                row =>
                                    row.hourly_cost_usd
                            )

                    }]

                },

                options: {

                    responsive: true,

                    maintainAspectRatio:
                        false

                }

            }
        );


    } catch (error) {

        console.error(
            "Cost:",
            error
        );

    }

}


/* ============================================================
   ML INSIGHTS
============================================================ */

async function loadMLInsights() {

    try {

        const data =
            await api(
                "/ml-insights"
            );


        setText(
            "mlR2",
            data.r2 ?? "--"
        );

        setText(
            "mlMAE",
            data.mae ?? "--"
        );

        setText(
            "mlRMSE",
            data.rmse ?? "--"
        );

        setText(
            "mlRows",
            data.training_rows_available
                ?? "--"
        );

        setText(
            "dashboardR2",
            data.r2
                ? (
                    Number(data.r2)
                    * 100
                ).toFixed(2) + "%"
                : "--"
        );


        createChart(
            "featureImportanceChart",
            {

                type: "bar",

                data: {

                    labels:
                        data.feature_importance
                        .map(
                            x =>
                                x.feature
                        ),

                    datasets: [{

                        label:
                            "Importance",

                        data:
                            data.feature_importance
                            .map(
                                x =>
                                    x.importance
                            )

                    }]

                },

                options: {

                    indexAxis: "y",

                    responsive: true,

                    maintainAspectRatio:
                        false

                }

            }
        );


    } catch (error) {

        console.error(
            "ML Insights:",
            error
        );

    }

}


/* ============================================================
   UPLOAD DATASET
============================================================ */

async function uploadDataset() {

    const input =
        $("datasetFile");

    const status =
        $("uploadStatus");


    if (
        !input ||
        !input.files ||
        !input.files.length
    ) {

        setText(
            "uploadStatus",
            "Please select a CSV file."
        );

        return;

    }


    const file =
        input.files[0];


    if (
        !file.name
            .toLowerCase()
            .endsWith(".csv")
    ) {

        setText(
            "uploadStatus",
            "Only CSV files are supported."
        );

        return;

    }


    setText(
        "uploadStatus",
        "Uploading and analyzing CSV..."
    );


    const formData =
        new FormData();

    formData.append(
        "file",
        file
    );


    try {

        const data =
            await api(
                "/upload-dataset",
                {

                    method: "POST",

                    body:
                        formData

                }
            );


        setText(
            "uploadStatus",
            `✅ ${data.filename} analyzed successfully.`
        );


        displayUploadAnalysis(
            data
        );


    } catch (error) {

        setText(
            "uploadStatus",
            "❌ " +
            error.message
        );

    }

}


/* ============================================================
   DISPLAY UPLOAD ANALYSIS
============================================================ */

function displayUploadAnalysis(data) {

    const summary =
        $("uploadSummary");

    if (summary) {

        summary.classList.remove(
            "hidden"
        );

    }


    setText(
        "uploadRows",
        data.rows
    );

    setText(
        "uploadColumns",
        data.columns
    );

    setText(
        "uploadMissing",
        data.missing_total
    );


    const carbon =
        data.carbon_analysis;


    setText(
        "uploadCarbon",
        carbon.available
            ? carbon.average
            : "N/A"
    );


    setText(
        "uploadP75",
        carbon.available
            ? carbon.threshold_75
            : "N/A"
    );


    setText(
        "uploadHighCarbon",
        carbon.available
            ? carbon.high_carbon_tasks
            : "N/A"
    );


    /* ------------------------------------
       DETECTED COLUMNS
    ------------------------------------ */

    const detected =
        $("detectedColumns");


    if (detected) {

        const d =
            data.detected_columns;


        detected.innerHTML = `

            <p>
                🌱 Carbon:
                <strong>
                    ${escapeHtml(
                        d.carbon || "Not detected"
                    )}
                </strong>
            </p>

            <p>
                ⚡ Energy:
                <strong>
                    ${escapeHtml(
                        d.energy || "Not detected"
                    )}
                </strong>
            </p>

            <p>
                🌍 Region:
                <strong>
                    ${escapeHtml(
                        d.region || "Not detected"
                    )}
                </strong>
            </p>

            <p>
                ♻️ Renewable:
                <strong>
                    ${escapeHtml(
                        d.renewable || "Not detected"
                    )}
                </strong>
            </p>

        `;

    }


    /* ------------------------------------
       NUMERIC TABLE
    ------------------------------------ */

    const numericTable =
        $("uploadNumericTable");


    if (numericTable) {

        numericTable.innerHTML =
            (
                data.numeric_columns
                || []
            )
            .map(
                row => `

                    <tr>

                        <td>
                            ${escapeHtml(
                                row.column
                            )}
                        </td>

                        <td>
                            ${row.average ?? "-"}
                        </td>

                        <td>
                            ${row.minimum ?? "-"}
                        </td>

                        <td>
                            ${row.maximum ?? "-"}
                        </td>

                    </tr>

                `
            )
            .join("");

    }


    /* ------------------------------------
       PREVIEW
    ------------------------------------ */

    renderUploadPreview(
        data.preview
    );


    /* ------------------------------------
       CARBON CHART
    ------------------------------------ */

    createChart(
        "uploadCarbonChart",
        {

            type: "bar",

            data: {

                labels:
                    (
                        data.carbon_chart
                        || []
                    )
                    .map(
                        x =>
                            x.range
                    ),

                datasets: [{

                    label:
                        "Tasks",

                    data:
                        (
                            data.carbon_chart
                            || []
                        )
                        .map(
                            x =>
                                x.count
                        )

                }]

            },

            options: {

                responsive: true,

                maintainAspectRatio:
                    false

            }

        }
    );

}


function renderUploadPreview(
    rows
) {

    const head =
        $("uploadPreviewHead");

    const body =
        $("uploadPreviewBody");


    if (!head || !body)
        return;


    if (!rows || rows.length === 0) {

        head.innerHTML = "";
        body.innerHTML = `
            <tr>
                <td>No rows found.</td>
            </tr>
        `;

        return;

    }


    const columns =
        Object.keys(
            rows[0]
        );


    head.innerHTML = `

        <tr>

            ${
                columns
                .map(
                    column =>
                        `<th>
                            ${escapeHtml(column)}
                         </th>`
                )
                .join("")
            }

        </tr>

    `;


    body.innerHTML =
        rows
        .map(
            row => `

                <tr>

                    ${
                        columns
                        .map(
                            column =>
                                `<td>
                                    ${escapeHtml(
                                        row[column]
                                    )}
                                 </td>`
                        )
                        .join("")
                    }

                </tr>

            `
        )
        .join("");

}


/* ============================================================
   REPORT
============================================================ */

async function loadReport() {

    try {

        const data =
            await api(
                "/report-summary"
            );


        const k =
            data.analytics.kpis;

        const ml =
            data.ml_insights;


        setText(
            "reportGenerated",
            "Generated: " +
            data.generated_at
        );

        setText(
            "reportTasks",
            k.total_tasks
        );

        setText(
            "reportCarbon",
            k.average_carbon +
            " gCO₂"
        );

        setText(
            "reportEnergy",
            k.average_energy +
            " kWh"
        );

        setText(
            "reportRenewable",
            k.average_renewable +
            "%"
        );

        setText(
            "reportR2",
            ml.r2
        );

        setText(
            "reportMAE",
            ml.mae
        );

        setText(
            "reportRMSE",
            ml.rmse
        );

        setText(
            "reportHighCarbon",
            k.high_carbon_tasks
        );


        const report =
            $("reportSummary");


        if (report) {

            report.innerHTML = `

                <h3>
                    Sustainability Summary
                </h3>

                <p>
                    CarbonShift analyzed
                    <strong>
                        ${k.total_tasks}
                    </strong>
                    workloads.
                </p>

                <p>
                    Average carbon emission:
                    <strong>
                        ${k.average_carbon}
                        gCO₂
                    </strong>
                </p>

                <p>
                    The 75th-percentile carbon threshold
                    is
                    <strong>
                        ${k.carbon_threshold_75}
                        gCO₂
                    </strong>.
                </p>

                <p>
                    Workloads above this threshold are
                    classified as high-carbon tasks.
                </p>

                <p>
                    The Random Forest model achieved
                    R² =
                    <strong>
                        ${ml.r2}
                    </strong>,
                    MAE =
                    <strong>
                        ${ml.mae}
                    </strong>,
                    and RMSE =
                    <strong>
                        ${ml.rmse}
                    </strong>.
                </p>

                <p>
                    Current scheduler weights:
                    Carbon =
                    <strong>
                        ${data.scheduler.carbon_weight * 100}%
                    </strong>,
                    Cost =
                    <strong>
                        ${data.scheduler.cost_weight * 100}%
                    </strong>.
                </p>

            `;

        }


    } catch (error) {

        console.error(
            "Report:",
            error
        );

    }

}


/* ============================================================
   DOWNLOAD REPORT
============================================================ */

async function downloadReport() {

    try {

        const data =
            await api(
                "/report-summary"
            );


        const k =
            data.analytics.kpis;

        const ml =
            data.ml_insights;


        const lines = [

            "CARBONSHIFT SUSTAINABILITY REPORT",

            "=================================",

            "",

            "Generated: " +
            data.generated_at,

            "",

            "ANALYTICS",

            "---------",

            `Total Tasks: ${k.total_tasks}`,

            `Average Carbon: ${k.average_carbon} gCO2`,

            `Average Energy: ${k.average_energy} kWh`,

            `Average Renewable: ${k.average_renewable}%`,

            `75th Percentile Threshold: ${k.carbon_threshold_75} gCO2`,

            `High Carbon Tasks: ${k.high_carbon_tasks}`,

            "",

            "ML MODEL",

            "--------",

            "Model: RandomForestRegressor",

            `R2: ${ml.r2}`,

            `MAE: ${ml.mae}`,

            `RMSE: ${ml.rmse}`,

            "",

            "SCHEDULER",

            "---------",

            `Carbon Weight: ${data.scheduler.carbon_weight * 100}%`,

            `Cost Weight: ${data.scheduler.cost_weight * 100}%`,

            "",

            data.scheduler.description,

            "",

            "CarbonShift uses project/prototype datasets."

        ];


        const blob =
            new Blob(
                [
                    lines.join("\n")
                ],
                {
                    type:
                        "text/plain"
                }
            );


        const url =
            URL.createObjectURL(
                blob
            );


        const link =
            document.createElement(
                "a"
            );

        link.href =
            url;

        link.download =
            "CarbonShift_Sustainability_Report.txt";


        document.body.appendChild(
            link
        );

        link.click();

        link.remove();


        URL.revokeObjectURL(
            url
        );


    } catch (error) {

        alert(
            "Report download failed: " +
            error.message
        );

    }

}


/* ============================================================
   SETTINGS
============================================================ */

async function loadSettings() {

    try {

        const data =
            await api(
                "/settings"
            );


        setText(
            "carbonWeight",
            Math.round(
                data.carbon_weight
                * 100
            )
        );


        setText(
            "costWeight",
            Math.round(
                data.cost_weight
                * 100
            )
        );


        if ($("carbonWeight"))
            $("carbonWeight").value =
                Math.round(
                    data.carbon_weight
                    * 100
                );


        if ($("costWeight"))
            $("costWeight").value =
                Math.round(
                    data.cost_weight
                    * 100
                );


        if ($("settingCarbon"))
            $("settingCarbon").checked =
                Boolean(
                    data.carbon_aware_scheduling
                );


        if ($("settingCost"))
            $("settingCost").checked =
                Boolean(
                    data.cost_optimization
                );


        if ($("settingDeadline"))
            $("settingDeadline").checked =
                Boolean(
                    data.deadline_checking
                );


    } catch (error) {

        console.error(
            "Settings:",
            error
        );

    }

}


async function saveSettings() {

    const carbon =
        Number(
            $("carbonWeight")?.value
            || 70
        );

    const cost =
        Number(
            $("costWeight")?.value
            || 30
        );


    if (
        carbon < 0 ||
        carbon > 100 ||
        cost < 0 ||
        cost > 100 ||
        carbon + cost !== 100
    ) {

        setText(
            "settingsMessage",
            "❌ Carbon Weight + Cost Weight must equal 100%."
        );

        return;

    }


    try {

        await api(
            "/settings",
            {

                method:
                    "POST",

                headers: {
                    "Content-Type":
                        "application/json"
                },

                body:
                    JSON.stringify({

                        carbon_aware_scheduling:
                            $("settingCarbon")
                                ?.checked
                            ?? true,

                        cost_optimization:
                            $("settingCost")
                                ?.checked
                            ?? true,

                        deadline_checking:
                            $("settingDeadline")
                                ?.checked
                            ?? true,

                        carbon_weight:
                            carbon / 100,

                        cost_weight:
                            cost / 100

                    })

            }
        );


        setText(
            "settingsMessage",
            "✅ Settings saved permanently."
        );


    } catch (error) {

        setText(
            "settingsMessage",
            "❌ " +
            error.message
        );

    }

}


/* ============================================================
   RESET HISTORY
============================================================ */

async function resetHistory() {

    try {

        await api(
            "/reset-history",
            {
                method: "POST"
            }
        );


        setText(
            "settingsMessage",
            "✅ Activity history reset successfully."
        );


    } catch (error) {

        setText(
            "settingsMessage",
            "❌ " +
            error.message
        );

    }

}


/* ============================================================
   BUTTONS
============================================================ */

function connectButtons() {

    $("predictBtn")
        ?.addEventListener(
            "click",
            predictCarbon
        );


    $("scheduleBtn")
        ?.addEventListener(
            "click",
            scheduleTask
        );


    $("schedulerPageBtn")
        ?.addEventListener(
            "click",
            scheduleTask
        );


    $("uploadBtn")
        ?.addEventListener(
            "click",
            uploadDataset
        );


    $("downloadReportBtn")
        ?.addEventListener(
            "click",
            downloadReport
        );


    $("saveSettingsBtn")
        ?.addEventListener(
            "click",
            saveSettings
        );


    $("resetHistoryBtn")
        ?.addEventListener(
            "click",
            resetHistory
        );

}


/* ============================================================
   STARTUP
============================================================ */

document.addEventListener(
    "DOMContentLoaded",
    async () => {

        setupNavigation();

        connectButtons();

        await checkHealth();

        await loadMLInsights();

        await loadAnalytics();

    }
);


/* ============================================================
   GLOBAL FUNCTIONS
============================================================ */

window.showSection =
    showSection;

window.predictCarbon =
    predictCarbon;

window.scheduleTask =
    scheduleTask;

window.uploadDataset =
    uploadDataset;

window.loadAnalytics =
    loadAnalytics;

window.loadForecast =
    loadForecast;

window.loadDatacenters =
    loadDatacenters;

window.loadCostAnalysis =
    loadCostAnalysis;

window.loadMLInsights =
    loadMLInsights;

window.loadReport =
    loadReport;

window.loadSettings =
    loadSettings;

window.saveSettings =
    saveSettings;

window.resetHistory =
    resetHistory;