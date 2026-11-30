// Fictional Meridian HR roster and logs from verified local pilot 05990b0.
(function () {
  'use strict';
  const fixture = {
  "vessel": {
    "id": "meridian",
    "name": "DEMO Meridian",
    "code": "DEMO-MERIDIAN"
  },
  "weekStart": "2026-11-23",
  "weekEnd": "2026-11-29",
  "zone": "UTC",
  "people": [
    {
      "id": "mira-vale",
      "name": "Mira Vale",
      "role": "Hydrographer",
      "assignments": [
        {
          "id": "52b3490b-1111-5bba-9017-a7834deae972",
          "startOn": "2026-11-21",
          "endOn": "2026-11-27",
          "startTime": "06:00",
          "endTime": "18:00",
          "timeZone": "UTC",
          "shiftName": "Hydrographer",
          "location": "DEMO Meridian",
          "status": "planned",
          "assignmentType": "offshore",
          "workDays": 0,
          "restDays": 0
        }
      ],
      "plan": [
        {
          "id": "plan/52b3490b-1111-5bba-9017-a7834deae972/2026-11-21",
          "sourceId": "52b3490b-1111-5bba-9017-a7834deae972",
          "source": "roster",
          "kind": "work",
          "activity": "watch",
          "start": "2026-11-21T06:00:00Z",
          "end": "2026-11-21T18:00:00Z"
        },
        {
          "id": "plan/52b3490b-1111-5bba-9017-a7834deae972/2026-11-22",
          "sourceId": "52b3490b-1111-5bba-9017-a7834deae972",
          "source": "roster",
          "kind": "work",
          "activity": "watch",
          "start": "2026-11-22T06:00:00Z",
          "end": "2026-11-22T18:00:00Z"
        },
        {
          "id": "plan/52b3490b-1111-5bba-9017-a7834deae972/2026-11-23",
          "sourceId": "52b3490b-1111-5bba-9017-a7834deae972",
          "source": "roster",
          "kind": "work",
          "activity": "watch",
          "start": "2026-11-23T06:00:00Z",
          "end": "2026-11-23T18:00:00Z"
        },
        {
          "id": "plan/52b3490b-1111-5bba-9017-a7834deae972/2026-11-24",
          "sourceId": "52b3490b-1111-5bba-9017-a7834deae972",
          "source": "roster",
          "kind": "work",
          "activity": "watch",
          "start": "2026-11-24T06:00:00Z",
          "end": "2026-11-24T18:00:00Z"
        },
        {
          "id": "plan/52b3490b-1111-5bba-9017-a7834deae972/2026-11-25",
          "sourceId": "52b3490b-1111-5bba-9017-a7834deae972",
          "source": "roster",
          "kind": "work",
          "activity": "watch",
          "start": "2026-11-25T06:00:00Z",
          "end": "2026-11-25T18:00:00Z"
        },
        {
          "id": "plan/52b3490b-1111-5bba-9017-a7834deae972/2026-11-26",
          "sourceId": "52b3490b-1111-5bba-9017-a7834deae972",
          "source": "roster",
          "kind": "work",
          "activity": "watch",
          "start": "2026-11-26T06:00:00Z",
          "end": "2026-11-26T18:00:00Z"
        },
        {
          "id": "plan/52b3490b-1111-5bba-9017-a7834deae972/2026-11-27",
          "sourceId": "52b3490b-1111-5bba-9017-a7834deae972",
          "source": "roster",
          "kind": "work",
          "activity": "watch",
          "start": "2026-11-27T06:00:00Z",
          "end": "2026-11-27T18:00:00Z"
        }
      ],
      "actual": [
        {
          "id": "log/meridian/mira-vale/2026-11-21/rest-am",
          "sourceId": "log/meridian/mira-vale/2026-11-21/rest-am",
          "source": "fixture",
          "kind": "rest",
          "activity": "rest",
          "start": "2026-11-21T00:00:00Z",
          "end": "2026-11-21T07:00:00Z"
        },
        {
          "id": "log/meridian/mira-vale/2026-11-21/work",
          "sourceId": "log/meridian/mira-vale/2026-11-21/work",
          "source": "fixture",
          "kind": "work",
          "activity": "routine",
          "start": "2026-11-21T07:00:00Z",
          "end": "2026-11-21T17:00:00Z"
        },
        {
          "id": "log/meridian/mira-vale/2026-11-21/rest-pm",
          "sourceId": "log/meridian/mira-vale/2026-11-21/rest-pm",
          "source": "fixture",
          "kind": "rest",
          "activity": "rest",
          "start": "2026-11-21T17:00:00Z",
          "end": "2026-11-22T00:00:00Z"
        },
        {
          "id": "log/meridian/mira-vale/2026-11-22/rest-am",
          "sourceId": "log/meridian/mira-vale/2026-11-22/rest-am",
          "source": "fixture",
          "kind": "rest",
          "activity": "rest",
          "start": "2026-11-22T00:00:00Z",
          "end": "2026-11-22T07:00:00Z"
        },
        {
          "id": "log/meridian/mira-vale/2026-11-22/work",
          "sourceId": "log/meridian/mira-vale/2026-11-22/work",
          "source": "fixture",
          "kind": "work",
          "activity": "routine",
          "start": "2026-11-22T07:00:00Z",
          "end": "2026-11-22T17:00:00Z"
        },
        {
          "id": "log/meridian/mira-vale/2026-11-22/rest-pm",
          "sourceId": "log/meridian/mira-vale/2026-11-22/rest-pm",
          "source": "fixture",
          "kind": "rest",
          "activity": "rest",
          "start": "2026-11-22T17:00:00Z",
          "end": "2026-11-23T00:00:00Z"
        },
        {
          "id": "log/meridian/mira-vale/2026-11-23/rest-am",
          "sourceId": "log/meridian/mira-vale/2026-11-23/rest-am",
          "source": "fixture",
          "kind": "rest",
          "activity": "rest",
          "start": "2026-11-23T00:00:00Z",
          "end": "2026-11-23T07:00:00Z"
        },
        {
          "id": "log/meridian/mira-vale/2026-11-23/work",
          "sourceId": "log/meridian/mira-vale/2026-11-23/work",
          "source": "fixture",
          "kind": "work",
          "activity": "routine",
          "start": "2026-11-23T07:00:00Z",
          "end": "2026-11-23T17:00:00Z"
        },
        {
          "id": "log/meridian/mira-vale/2026-11-23/rest-pm",
          "sourceId": "log/meridian/mira-vale/2026-11-23/rest-pm",
          "source": "fixture",
          "kind": "rest",
          "activity": "rest",
          "start": "2026-11-23T17:00:00Z",
          "end": "2026-11-24T00:00:00Z"
        },
        {
          "id": "log/meridian/mira-vale/2026-11-24/rest-am",
          "sourceId": "log/meridian/mira-vale/2026-11-24/rest-am",
          "source": "fixture",
          "kind": "rest",
          "activity": "rest",
          "start": "2026-11-24T00:00:00Z",
          "end": "2026-11-24T07:00:00Z"
        },
        {
          "id": "log/meridian/mira-vale/2026-11-24/work",
          "sourceId": "log/meridian/mira-vale/2026-11-24/work",
          "source": "fixture",
          "kind": "work",
          "activity": "routine",
          "start": "2026-11-24T07:00:00Z",
          "end": "2026-11-24T17:00:00Z"
        },
        {
          "id": "log/meridian/mira-vale/2026-11-24/rest-pm",
          "sourceId": "log/meridian/mira-vale/2026-11-24/rest-pm",
          "source": "fixture",
          "kind": "rest",
          "activity": "rest",
          "start": "2026-11-24T17:00:00Z",
          "end": "2026-11-25T00:00:00Z"
        },
        {
          "id": "log/meridian/mira-vale/2026-11-25/rest-am",
          "sourceId": "log/meridian/mira-vale/2026-11-25/rest-am",
          "source": "fixture",
          "kind": "rest",
          "activity": "rest",
          "start": "2026-11-25T00:00:00Z",
          "end": "2026-11-25T07:00:00Z"
        },
        {
          "id": "log/meridian/mira-vale/2026-11-25/work",
          "sourceId": "log/meridian/mira-vale/2026-11-25/work",
          "source": "fixture",
          "kind": "work",
          "activity": "routine",
          "start": "2026-11-25T07:00:00Z",
          "end": "2026-11-25T17:00:00Z"
        },
        {
          "id": "log/meridian/mira-vale/2026-11-25/rest-pm",
          "sourceId": "log/meridian/mira-vale/2026-11-25/rest-pm",
          "source": "fixture",
          "kind": "rest",
          "activity": "rest",
          "start": "2026-11-25T17:00:00Z",
          "end": "2026-11-26T00:00:00Z"
        },
        {
          "id": "log/meridian/mira-vale/2026-11-26/rest-am",
          "sourceId": "log/meridian/mira-vale/2026-11-26/rest-am",
          "source": "fixture",
          "kind": "rest",
          "activity": "rest",
          "start": "2026-11-26T00:00:00Z",
          "end": "2026-11-26T07:00:00Z"
        },
        {
          "id": "log/meridian/mira-vale/2026-11-26/work",
          "sourceId": "log/meridian/mira-vale/2026-11-26/work",
          "source": "fixture",
          "kind": "work",
          "activity": "routine",
          "start": "2026-11-26T07:00:00Z",
          "end": "2026-11-26T17:00:00Z"
        },
        {
          "id": "log/meridian/mira-vale/2026-11-26/rest-pm",
          "sourceId": "log/meridian/mira-vale/2026-11-26/rest-pm",
          "source": "fixture",
          "kind": "rest",
          "activity": "rest",
          "start": "2026-11-26T17:00:00Z",
          "end": "2026-11-27T00:00:00Z"
        },
        {
          "id": "log/meridian/mira-vale/2026-11-27/rest-am",
          "sourceId": "log/meridian/mira-vale/2026-11-27/rest-am",
          "source": "fixture",
          "kind": "rest",
          "activity": "rest",
          "start": "2026-11-27T00:00:00Z",
          "end": "2026-11-27T07:00:00Z"
        },
        {
          "id": "log/meridian/mira-vale/2026-11-27/work",
          "sourceId": "log/meridian/mira-vale/2026-11-27/work",
          "source": "fixture",
          "kind": "work",
          "activity": "routine",
          "start": "2026-11-27T07:00:00Z",
          "end": "2026-11-27T17:00:00Z"
        },
        {
          "id": "log/meridian/mira-vale/2026-11-27/rest-pm",
          "sourceId": "log/meridian/mira-vale/2026-11-27/rest-pm",
          "source": "fixture",
          "kind": "rest",
          "activity": "rest",
          "start": "2026-11-27T17:00:00Z",
          "end": "2026-11-28T00:00:00Z"
        }
      ]
    },
    {
      "id": "nila-arden",
      "name": "Nila Arden",
      "role": "Survey engineer",
      "assignments": [
        {
          "id": "596771c9-0712-5b8b-9849-7688fe9bc07e",
          "startOn": "2026-11-20",
          "endOn": "2026-12-03",
          "startTime": "06:00",
          "endTime": "18:00",
          "timeZone": "UTC",
          "shiftName": "Survey engineer",
          "location": "DEMO Meridian",
          "status": "planned",
          "assignmentType": "offshore",
          "workDays": 0,
          "restDays": 0
        }
      ],
      "plan": [
        {
          "id": "plan/596771c9-0712-5b8b-9849-7688fe9bc07e/2026-11-20",
          "sourceId": "596771c9-0712-5b8b-9849-7688fe9bc07e",
          "source": "roster",
          "kind": "work",
          "activity": "watch",
          "start": "2026-11-20T06:00:00Z",
          "end": "2026-11-20T18:00:00Z"
        },
        {
          "id": "plan/596771c9-0712-5b8b-9849-7688fe9bc07e/2026-11-21",
          "sourceId": "596771c9-0712-5b8b-9849-7688fe9bc07e",
          "source": "roster",
          "kind": "work",
          "activity": "watch",
          "start": "2026-11-21T06:00:00Z",
          "end": "2026-11-21T18:00:00Z"
        },
        {
          "id": "plan/596771c9-0712-5b8b-9849-7688fe9bc07e/2026-11-22",
          "sourceId": "596771c9-0712-5b8b-9849-7688fe9bc07e",
          "source": "roster",
          "kind": "work",
          "activity": "watch",
          "start": "2026-11-22T06:00:00Z",
          "end": "2026-11-22T18:00:00Z"
        },
        {
          "id": "plan/596771c9-0712-5b8b-9849-7688fe9bc07e/2026-11-23",
          "sourceId": "596771c9-0712-5b8b-9849-7688fe9bc07e",
          "source": "roster",
          "kind": "work",
          "activity": "watch",
          "start": "2026-11-23T06:00:00Z",
          "end": "2026-11-23T18:00:00Z"
        },
        {
          "id": "plan/596771c9-0712-5b8b-9849-7688fe9bc07e/2026-11-24",
          "sourceId": "596771c9-0712-5b8b-9849-7688fe9bc07e",
          "source": "roster",
          "kind": "work",
          "activity": "watch",
          "start": "2026-11-24T06:00:00Z",
          "end": "2026-11-24T18:00:00Z"
        },
        {
          "id": "plan/596771c9-0712-5b8b-9849-7688fe9bc07e/2026-11-25",
          "sourceId": "596771c9-0712-5b8b-9849-7688fe9bc07e",
          "source": "roster",
          "kind": "work",
          "activity": "watch",
          "start": "2026-11-25T06:00:00Z",
          "end": "2026-11-25T18:00:00Z"
        },
        {
          "id": "plan/596771c9-0712-5b8b-9849-7688fe9bc07e/2026-11-26",
          "sourceId": "596771c9-0712-5b8b-9849-7688fe9bc07e",
          "source": "roster",
          "kind": "work",
          "activity": "watch",
          "start": "2026-11-26T06:00:00Z",
          "end": "2026-11-26T18:00:00Z"
        },
        {
          "id": "plan/596771c9-0712-5b8b-9849-7688fe9bc07e/2026-11-27",
          "sourceId": "596771c9-0712-5b8b-9849-7688fe9bc07e",
          "source": "roster",
          "kind": "work",
          "activity": "watch",
          "start": "2026-11-27T06:00:00Z",
          "end": "2026-11-27T18:00:00Z"
        },
        {
          "id": "plan/596771c9-0712-5b8b-9849-7688fe9bc07e/2026-11-28",
          "sourceId": "596771c9-0712-5b8b-9849-7688fe9bc07e",
          "source": "roster",
          "kind": "work",
          "activity": "watch",
          "start": "2026-11-28T06:00:00Z",
          "end": "2026-11-28T18:00:00Z"
        },
        {
          "id": "plan/596771c9-0712-5b8b-9849-7688fe9bc07e/2026-11-29",
          "sourceId": "596771c9-0712-5b8b-9849-7688fe9bc07e",
          "source": "roster",
          "kind": "work",
          "activity": "watch",
          "start": "2026-11-29T06:00:00Z",
          "end": "2026-11-29T18:00:00Z"
        }
      ],
      "actual": [
        {
          "id": "log/meridian/nila-arden/2026-11-16/rest-am",
          "sourceId": "log/meridian/nila-arden/2026-11-16/rest-am",
          "source": "fixture",
          "kind": "rest",
          "activity": "rest",
          "start": "2026-11-16T00:00:00Z",
          "end": "2026-11-16T06:00:00Z",
          "provenance": "previous-rotation-log"
        },
        {
          "id": "log/meridian/nila-arden/2026-11-16/work",
          "sourceId": "log/meridian/nila-arden/2026-11-16/work",
          "source": "fixture",
          "kind": "work",
          "activity": "routine",
          "start": "2026-11-16T06:00:00Z",
          "end": "2026-11-16T18:00:00Z",
          "provenance": "previous-rotation-log"
        },
        {
          "id": "log/meridian/nila-arden/2026-11-16/rest-pm",
          "sourceId": "log/meridian/nila-arden/2026-11-16/rest-pm",
          "source": "fixture",
          "kind": "rest",
          "activity": "rest",
          "start": "2026-11-16T18:00:00Z",
          "end": "2026-11-17T00:00:00Z",
          "provenance": "previous-rotation-log"
        },
        {
          "id": "log/meridian/nila-arden/2026-11-17/rest-am",
          "sourceId": "log/meridian/nila-arden/2026-11-17/rest-am",
          "source": "fixture",
          "kind": "rest",
          "activity": "rest",
          "start": "2026-11-17T00:00:00Z",
          "end": "2026-11-17T06:00:00Z",
          "provenance": "previous-rotation-log"
        },
        {
          "id": "log/meridian/nila-arden/2026-11-17/work",
          "sourceId": "log/meridian/nila-arden/2026-11-17/work",
          "source": "fixture",
          "kind": "work",
          "activity": "routine",
          "start": "2026-11-17T06:00:00Z",
          "end": "2026-11-17T18:00:00Z",
          "provenance": "previous-rotation-log"
        },
        {
          "id": "log/meridian/nila-arden/2026-11-17/rest-pm",
          "sourceId": "log/meridian/nila-arden/2026-11-17/rest-pm",
          "source": "fixture",
          "kind": "rest",
          "activity": "rest",
          "start": "2026-11-17T18:00:00Z",
          "end": "2026-11-18T00:00:00Z",
          "provenance": "previous-rotation-log"
        },
        {
          "id": "log/meridian/nila-arden/2026-11-18/rest-am",
          "sourceId": "log/meridian/nila-arden/2026-11-18/rest-am",
          "source": "fixture",
          "kind": "rest",
          "activity": "rest",
          "start": "2026-11-18T00:00:00Z",
          "end": "2026-11-18T06:00:00Z",
          "provenance": "previous-rotation-log"
        },
        {
          "id": "log/meridian/nila-arden/2026-11-18/work",
          "sourceId": "log/meridian/nila-arden/2026-11-18/work",
          "source": "fixture",
          "kind": "work",
          "activity": "routine",
          "start": "2026-11-18T06:00:00Z",
          "end": "2026-11-18T18:00:00Z",
          "provenance": "previous-rotation-log"
        },
        {
          "id": "log/meridian/nila-arden/2026-11-18/rest-pm",
          "sourceId": "log/meridian/nila-arden/2026-11-18/rest-pm",
          "source": "fixture",
          "kind": "rest",
          "activity": "rest",
          "start": "2026-11-18T18:00:00Z",
          "end": "2026-11-19T00:00:00Z",
          "provenance": "previous-rotation-log"
        },
        {
          "id": "log/meridian/nila-arden/2026-11-19/rest-am",
          "sourceId": "log/meridian/nila-arden/2026-11-19/rest-am",
          "source": "fixture",
          "kind": "rest",
          "activity": "rest",
          "start": "2026-11-19T00:00:00Z",
          "end": "2026-11-19T06:00:00Z",
          "provenance": "previous-rotation-log"
        },
        {
          "id": "log/meridian/nila-arden/2026-11-19/work",
          "sourceId": "log/meridian/nila-arden/2026-11-19/work",
          "source": "fixture",
          "kind": "work",
          "activity": "routine",
          "start": "2026-11-19T06:00:00Z",
          "end": "2026-11-19T18:00:00Z",
          "provenance": "previous-rotation-log"
        },
        {
          "id": "log/meridian/nila-arden/2026-11-19/rest-pm",
          "sourceId": "log/meridian/nila-arden/2026-11-19/rest-pm",
          "source": "fixture",
          "kind": "rest",
          "activity": "rest",
          "start": "2026-11-19T18:00:00Z",
          "end": "2026-11-20T00:00:00Z",
          "provenance": "previous-rotation-log"
        },
        {
          "id": "log/meridian/nila-arden/2026-11-20/rest-am",
          "sourceId": "log/meridian/nila-arden/2026-11-20/rest-am",
          "source": "fixture",
          "kind": "rest",
          "activity": "rest",
          "start": "2026-11-20T00:00:00Z",
          "end": "2026-11-20T06:00:00Z"
        },
        {
          "id": "log/meridian/nila-arden/2026-11-20/work",
          "sourceId": "log/meridian/nila-arden/2026-11-20/work",
          "source": "fixture",
          "kind": "work",
          "activity": "routine",
          "start": "2026-11-20T06:00:00Z",
          "end": "2026-11-20T18:00:00Z"
        },
        {
          "id": "log/meridian/nila-arden/2026-11-20/rest-pm",
          "sourceId": "log/meridian/nila-arden/2026-11-20/rest-pm",
          "source": "fixture",
          "kind": "rest",
          "activity": "rest",
          "start": "2026-11-20T18:00:00Z",
          "end": "2026-11-21T00:00:00Z"
        },
        {
          "id": "log/meridian/nila-arden/2026-11-21/rest-am",
          "sourceId": "log/meridian/nila-arden/2026-11-21/rest-am",
          "source": "fixture",
          "kind": "rest",
          "activity": "rest",
          "start": "2026-11-21T00:00:00Z",
          "end": "2026-11-21T06:00:00Z"
        },
        {
          "id": "log/meridian/nila-arden/2026-11-21/work",
          "sourceId": "log/meridian/nila-arden/2026-11-21/work",
          "source": "fixture",
          "kind": "work",
          "activity": "routine",
          "start": "2026-11-21T06:00:00Z",
          "end": "2026-11-21T18:00:00Z"
        },
        {
          "id": "log/meridian/nila-arden/2026-11-21/rest-pm",
          "sourceId": "log/meridian/nila-arden/2026-11-21/rest-pm",
          "source": "fixture",
          "kind": "rest",
          "activity": "rest",
          "start": "2026-11-21T18:00:00Z",
          "end": "2026-11-22T00:00:00Z"
        },
        {
          "id": "log/meridian/nila-arden/2026-11-22/rest-am",
          "sourceId": "log/meridian/nila-arden/2026-11-22/rest-am",
          "source": "fixture",
          "kind": "rest",
          "activity": "rest",
          "start": "2026-11-22T00:00:00Z",
          "end": "2026-11-22T06:00:00Z"
        },
        {
          "id": "log/meridian/nila-arden/2026-11-22/work",
          "sourceId": "log/meridian/nila-arden/2026-11-22/work",
          "source": "fixture",
          "kind": "work",
          "activity": "routine",
          "start": "2026-11-22T06:00:00Z",
          "end": "2026-11-22T18:00:00Z"
        },
        {
          "id": "log/meridian/nila-arden/2026-11-22/rest-pm",
          "sourceId": "log/meridian/nila-arden/2026-11-22/rest-pm",
          "source": "fixture",
          "kind": "rest",
          "activity": "rest",
          "start": "2026-11-22T18:00:00Z",
          "end": "2026-11-23T00:00:00Z"
        },
        {
          "id": "log/meridian/nila-arden/2026-11-23/rest-am",
          "sourceId": "log/meridian/nila-arden/2026-11-23/rest-am",
          "source": "fixture",
          "kind": "rest",
          "activity": "rest",
          "start": "2026-11-23T00:00:00Z",
          "end": "2026-11-23T06:00:00Z"
        },
        {
          "id": "log/meridian/nila-arden/2026-11-23/work",
          "sourceId": "log/meridian/nila-arden/2026-11-23/work",
          "source": "fixture",
          "kind": "work",
          "activity": "routine",
          "start": "2026-11-23T06:00:00Z",
          "end": "2026-11-23T18:00:00Z"
        },
        {
          "id": "log/meridian/nila-arden/2026-11-23/rest-pm",
          "sourceId": "log/meridian/nila-arden/2026-11-23/rest-pm",
          "source": "fixture",
          "kind": "rest",
          "activity": "rest",
          "start": "2026-11-23T18:00:00Z",
          "end": "2026-11-24T00:00:00Z"
        },
        {
          "id": "log/meridian/nila-arden/2026-11-24/rest-am",
          "sourceId": "log/meridian/nila-arden/2026-11-24/rest-am",
          "source": "fixture",
          "kind": "rest",
          "activity": "rest",
          "start": "2026-11-24T00:00:00Z",
          "end": "2026-11-24T06:00:00Z"
        },
        {
          "id": "log/meridian/nila-arden/2026-11-24/work",
          "sourceId": "log/meridian/nila-arden/2026-11-24/work",
          "source": "fixture",
          "kind": "work",
          "activity": "routine",
          "start": "2026-11-24T06:00:00Z",
          "end": "2026-11-24T18:00:00Z"
        },
        {
          "id": "log/meridian/nila-arden/2026-11-24/rest-pm",
          "sourceId": "log/meridian/nila-arden/2026-11-24/rest-pm",
          "source": "fixture",
          "kind": "rest",
          "activity": "rest",
          "start": "2026-11-24T18:00:00Z",
          "end": "2026-11-25T00:00:00Z"
        },
        {
          "id": "log/meridian/nila-arden/2026-11-24/drill",
          "sourceId": "log/meridian/nila-arden/2026-11-24/drill",
          "source": "fixture",
          "kind": "work",
          "activity": "drill",
          "start": "2026-11-24T22:00:00Z",
          "end": "2026-11-24T23:00:00Z"
        },
        {
          "id": "log/meridian/nila-arden/2026-11-25/rest-am",
          "sourceId": "log/meridian/nila-arden/2026-11-25/rest-am",
          "source": "fixture",
          "kind": "rest",
          "activity": "rest",
          "start": "2026-11-25T00:00:00Z",
          "end": "2026-11-25T06:00:00Z"
        },
        {
          "id": "log/meridian/nila-arden/2026-11-25/callout",
          "sourceId": "log/meridian/nila-arden/2026-11-25/callout",
          "source": "fixture",
          "kind": "work",
          "activity": "callout",
          "start": "2026-11-25T01:00:00Z",
          "end": "2026-11-25T04:00:00Z"
        },
        {
          "id": "log/meridian/nila-arden/2026-11-25/work",
          "sourceId": "log/meridian/nila-arden/2026-11-25/work",
          "source": "fixture",
          "kind": "work",
          "activity": "routine",
          "start": "2026-11-25T06:00:00Z",
          "end": "2026-11-25T18:00:00Z"
        },
        {
          "id": "log/meridian/nila-arden/2026-11-25/rest-pm",
          "sourceId": "log/meridian/nila-arden/2026-11-25/rest-pm",
          "source": "fixture",
          "kind": "rest",
          "activity": "rest",
          "start": "2026-11-25T18:00:00Z",
          "end": "2026-11-26T00:00:00Z"
        },
        {
          "id": "log/meridian/nila-arden/2026-11-26/rest-am",
          "sourceId": "log/meridian/nila-arden/2026-11-26/rest-am",
          "source": "fixture",
          "kind": "rest",
          "activity": "rest",
          "start": "2026-11-26T00:00:00Z",
          "end": "2026-11-26T06:00:00Z"
        },
        {
          "id": "log/meridian/nila-arden/2026-11-26/work",
          "sourceId": "log/meridian/nila-arden/2026-11-26/work",
          "source": "fixture",
          "kind": "work",
          "activity": "routine",
          "start": "2026-11-26T06:00:00Z",
          "end": "2026-11-26T18:00:00Z"
        },
        {
          "id": "log/meridian/nila-arden/2026-11-26/rest-pm",
          "sourceId": "log/meridian/nila-arden/2026-11-26/rest-pm",
          "source": "fixture",
          "kind": "rest",
          "activity": "rest",
          "start": "2026-11-26T18:00:00Z",
          "end": "2026-11-27T00:00:00Z"
        },
        {
          "id": "log/meridian/nila-arden/2026-11-27/rest-am",
          "sourceId": "log/meridian/nila-arden/2026-11-27/rest-am",
          "source": "fixture",
          "kind": "rest",
          "activity": "rest",
          "start": "2026-11-27T00:00:00Z",
          "end": "2026-11-27T06:00:00Z"
        },
        {
          "id": "log/meridian/nila-arden/2026-11-27/work",
          "sourceId": "log/meridian/nila-arden/2026-11-27/work",
          "source": "fixture",
          "kind": "work",
          "activity": "routine",
          "start": "2026-11-27T06:00:00Z",
          "end": "2026-11-27T18:00:00Z"
        },
        {
          "id": "log/meridian/nila-arden/2026-11-27/rest-pm",
          "sourceId": "log/meridian/nila-arden/2026-11-27/rest-pm",
          "source": "fixture",
          "kind": "rest",
          "activity": "rest",
          "start": "2026-11-27T18:00:00Z",
          "end": "2026-11-28T00:00:00Z"
        },
        {
          "id": "log/meridian/nila-arden/2026-11-28/rest-am",
          "sourceId": "log/meridian/nila-arden/2026-11-28/rest-am",
          "source": "fixture",
          "kind": "rest",
          "activity": "rest",
          "start": "2026-11-28T00:00:00Z",
          "end": "2026-11-28T06:00:00Z"
        },
        {
          "id": "log/meridian/nila-arden/2026-11-28/work",
          "sourceId": "log/meridian/nila-arden/2026-11-28/work",
          "source": "fixture",
          "kind": "work",
          "activity": "routine",
          "start": "2026-11-28T06:00:00Z",
          "end": "2026-11-28T18:00:00Z"
        },
        {
          "id": "log/meridian/nila-arden/2026-11-28/rest-pm",
          "sourceId": "log/meridian/nila-arden/2026-11-28/rest-pm",
          "source": "fixture",
          "kind": "rest",
          "activity": "rest",
          "start": "2026-11-28T18:00:00Z",
          "end": "2026-11-29T00:00:00Z"
        },
        {
          "id": "log/meridian/nila-arden/2026-11-29/rest-am",
          "sourceId": "log/meridian/nila-arden/2026-11-29/rest-am",
          "source": "fixture",
          "kind": "rest",
          "activity": "rest",
          "start": "2026-11-29T00:00:00Z",
          "end": "2026-11-29T06:00:00Z"
        },
        {
          "id": "log/meridian/nila-arden/2026-11-29/work",
          "sourceId": "log/meridian/nila-arden/2026-11-29/work",
          "source": "fixture",
          "kind": "work",
          "activity": "routine",
          "start": "2026-11-29T06:00:00Z",
          "end": "2026-11-29T18:00:00Z"
        },
        {
          "id": "log/meridian/nila-arden/2026-11-29/rest-pm",
          "sourceId": "log/meridian/nila-arden/2026-11-29/rest-pm",
          "source": "fixture",
          "kind": "rest",
          "activity": "rest",
          "start": "2026-11-29T18:00:00Z",
          "end": "2026-11-30T00:00:00Z"
        }
      ]
    },
    {
      "id": "oren-north",
      "name": "Oren North",
      "role": "Sonar operator",
      "assignments": [
        {
          "id": "d9202090-1f7c-594e-ba1a-ff2e1c1654b8",
          "startOn": "2026-11-23",
          "endOn": "2026-12-04",
          "startTime": "06:00",
          "endTime": "18:00",
          "timeZone": "UTC",
          "shiftName": "Sonar operator",
          "location": "DEMO Meridian",
          "status": "planned",
          "assignmentType": "offshore",
          "workDays": 0,
          "restDays": 0
        }
      ],
      "plan": [
        {
          "id": "plan/d9202090-1f7c-594e-ba1a-ff2e1c1654b8/2026-11-23",
          "sourceId": "d9202090-1f7c-594e-ba1a-ff2e1c1654b8",
          "source": "roster",
          "kind": "work",
          "activity": "watch",
          "start": "2026-11-23T06:00:00Z",
          "end": "2026-11-23T18:00:00Z"
        },
        {
          "id": "plan/d9202090-1f7c-594e-ba1a-ff2e1c1654b8/2026-11-24",
          "sourceId": "d9202090-1f7c-594e-ba1a-ff2e1c1654b8",
          "source": "roster",
          "kind": "work",
          "activity": "watch",
          "start": "2026-11-24T06:00:00Z",
          "end": "2026-11-24T18:00:00Z"
        },
        {
          "id": "plan/d9202090-1f7c-594e-ba1a-ff2e1c1654b8/2026-11-25",
          "sourceId": "d9202090-1f7c-594e-ba1a-ff2e1c1654b8",
          "source": "roster",
          "kind": "work",
          "activity": "watch",
          "start": "2026-11-25T06:00:00Z",
          "end": "2026-11-25T18:00:00Z"
        },
        {
          "id": "plan/d9202090-1f7c-594e-ba1a-ff2e1c1654b8/2026-11-26",
          "sourceId": "d9202090-1f7c-594e-ba1a-ff2e1c1654b8",
          "source": "roster",
          "kind": "work",
          "activity": "watch",
          "start": "2026-11-26T06:00:00Z",
          "end": "2026-11-26T18:00:00Z"
        },
        {
          "id": "plan/d9202090-1f7c-594e-ba1a-ff2e1c1654b8/2026-11-27",
          "sourceId": "d9202090-1f7c-594e-ba1a-ff2e1c1654b8",
          "source": "roster",
          "kind": "work",
          "activity": "watch",
          "start": "2026-11-27T06:00:00Z",
          "end": "2026-11-27T18:00:00Z"
        },
        {
          "id": "plan/d9202090-1f7c-594e-ba1a-ff2e1c1654b8/2026-11-28",
          "sourceId": "d9202090-1f7c-594e-ba1a-ff2e1c1654b8",
          "source": "roster",
          "kind": "work",
          "activity": "watch",
          "start": "2026-11-28T06:00:00Z",
          "end": "2026-11-28T18:00:00Z"
        },
        {
          "id": "plan/d9202090-1f7c-594e-ba1a-ff2e1c1654b8/2026-11-29",
          "sourceId": "d9202090-1f7c-594e-ba1a-ff2e1c1654b8",
          "source": "roster",
          "kind": "work",
          "activity": "watch",
          "start": "2026-11-29T06:00:00Z",
          "end": "2026-11-29T18:00:00Z"
        }
      ],
      "actual": [
        {
          "id": "log/meridian/oren-north/2026-11-23/rest-am",
          "sourceId": "log/meridian/oren-north/2026-11-23/rest-am",
          "source": "fixture",
          "kind": "rest",
          "activity": "rest",
          "start": "2026-11-23T00:00:00Z",
          "end": "2026-11-23T06:00:00Z"
        },
        {
          "id": "log/meridian/oren-north/2026-11-23/work",
          "sourceId": "log/meridian/oren-north/2026-11-23/work",
          "source": "fixture",
          "kind": "work",
          "activity": "routine",
          "start": "2026-11-23T06:00:00Z",
          "end": "2026-11-23T18:00:00Z"
        },
        {
          "id": "log/meridian/oren-north/2026-11-23/rest-pm",
          "sourceId": "log/meridian/oren-north/2026-11-23/rest-pm",
          "source": "fixture",
          "kind": "rest",
          "activity": "rest",
          "start": "2026-11-23T18:00:00Z",
          "end": "2026-11-24T00:00:00Z"
        },
        {
          "id": "log/meridian/oren-north/2026-11-24/rest-am",
          "sourceId": "log/meridian/oren-north/2026-11-24/rest-am",
          "source": "fixture",
          "kind": "rest",
          "activity": "rest",
          "start": "2026-11-24T00:00:00Z",
          "end": "2026-11-24T06:00:00Z"
        },
        {
          "id": "log/meridian/oren-north/2026-11-24/work",
          "sourceId": "log/meridian/oren-north/2026-11-24/work",
          "source": "fixture",
          "kind": "work",
          "activity": "routine",
          "start": "2026-11-24T06:00:00Z",
          "end": "2026-11-24T18:00:00Z"
        },
        {
          "id": "log/meridian/oren-north/2026-11-24/rest-pm",
          "sourceId": "log/meridian/oren-north/2026-11-24/rest-pm",
          "source": "fixture",
          "kind": "rest",
          "activity": "rest",
          "start": "2026-11-24T18:00:00Z",
          "end": "2026-11-25T00:00:00Z"
        },
        {
          "id": "log/meridian/oren-north/2026-11-25/rest-am",
          "sourceId": "log/meridian/oren-north/2026-11-25/rest-am",
          "source": "fixture",
          "kind": "rest",
          "activity": "rest",
          "start": "2026-11-25T00:00:00Z",
          "end": "2026-11-25T06:00:00Z"
        },
        {
          "id": "log/meridian/oren-north/2026-11-25/work",
          "sourceId": "log/meridian/oren-north/2026-11-25/work",
          "source": "fixture",
          "kind": "work",
          "activity": "routine",
          "start": "2026-11-25T06:00:00Z",
          "end": "2026-11-25T18:00:00Z"
        },
        {
          "id": "log/meridian/oren-north/2026-11-25/rest-pm",
          "sourceId": "log/meridian/oren-north/2026-11-25/rest-pm",
          "source": "fixture",
          "kind": "rest",
          "activity": "rest",
          "start": "2026-11-25T18:00:00Z",
          "end": "2026-11-26T00:00:00Z"
        },
        {
          "id": "log/meridian/oren-north/2026-11-27/rest-am",
          "sourceId": "log/meridian/oren-north/2026-11-27/rest-am",
          "source": "fixture",
          "kind": "rest",
          "activity": "rest",
          "start": "2026-11-27T00:00:00Z",
          "end": "2026-11-27T06:00:00Z"
        },
        {
          "id": "log/meridian/oren-north/2026-11-27/work",
          "sourceId": "log/meridian/oren-north/2026-11-27/work",
          "source": "fixture",
          "kind": "work",
          "activity": "routine",
          "start": "2026-11-27T06:00:00Z",
          "end": "2026-11-27T18:00:00Z"
        },
        {
          "id": "log/meridian/oren-north/2026-11-27/rest-pm",
          "sourceId": "log/meridian/oren-north/2026-11-27/rest-pm",
          "source": "fixture",
          "kind": "rest",
          "activity": "rest",
          "start": "2026-11-27T18:00:00Z",
          "end": "2026-11-28T00:00:00Z"
        },
        {
          "id": "log/meridian/oren-north/2026-11-28/rest-am",
          "sourceId": "log/meridian/oren-north/2026-11-28/rest-am",
          "source": "fixture",
          "kind": "rest",
          "activity": "rest",
          "start": "2026-11-28T00:00:00Z",
          "end": "2026-11-28T06:00:00Z"
        },
        {
          "id": "log/meridian/oren-north/2026-11-28/work",
          "sourceId": "log/meridian/oren-north/2026-11-28/work",
          "source": "fixture",
          "kind": "work",
          "activity": "routine",
          "start": "2026-11-28T06:00:00Z",
          "end": "2026-11-28T18:00:00Z"
        },
        {
          "id": "log/meridian/oren-north/2026-11-28/rest-pm",
          "sourceId": "log/meridian/oren-north/2026-11-28/rest-pm",
          "source": "fixture",
          "kind": "rest",
          "activity": "rest",
          "start": "2026-11-28T18:00:00Z",
          "end": "2026-11-29T00:00:00Z"
        },
        {
          "id": "log/meridian/oren-north/2026-11-29/rest-am",
          "sourceId": "log/meridian/oren-north/2026-11-29/rest-am",
          "source": "fixture",
          "kind": "rest",
          "activity": "rest",
          "start": "2026-11-29T00:00:00Z",
          "end": "2026-11-29T06:00:00Z"
        },
        {
          "id": "log/meridian/oren-north/2026-11-29/work",
          "sourceId": "log/meridian/oren-north/2026-11-29/work",
          "source": "fixture",
          "kind": "work",
          "activity": "routine",
          "start": "2026-11-29T06:00:00Z",
          "end": "2026-11-29T18:00:00Z"
        },
        {
          "id": "log/meridian/oren-north/2026-11-29/rest-pm",
          "sourceId": "log/meridian/oren-north/2026-11-29/rest-pm",
          "source": "fixture",
          "kind": "rest",
          "activity": "rest",
          "start": "2026-11-29T18:00:00Z",
          "end": "2026-11-30T00:00:00Z"
        }
      ]
    },
    {
      "id": "vera-brook",
      "name": "Vera Brook",
      "role": "Deck supervisor",
      "assignments": [
        {
          "id": "319da134-4c50-5a81-8050-46c5015ef450",
          "startOn": "2026-11-25",
          "endOn": "2026-12-06",
          "startTime": "06:00",
          "endTime": "18:00",
          "timeZone": "UTC",
          "shiftName": "Deck supervisor",
          "location": "DEMO Meridian",
          "status": "planned",
          "assignmentType": "offshore",
          "workDays": 0,
          "restDays": 0
        }
      ],
      "plan": [
        {
          "id": "plan/319da134-4c50-5a81-8050-46c5015ef450/2026-11-25",
          "sourceId": "319da134-4c50-5a81-8050-46c5015ef450",
          "source": "roster",
          "kind": "work",
          "activity": "watch",
          "start": "2026-11-25T06:00:00Z",
          "end": "2026-11-25T18:00:00Z"
        },
        {
          "id": "plan/319da134-4c50-5a81-8050-46c5015ef450/2026-11-26",
          "sourceId": "319da134-4c50-5a81-8050-46c5015ef450",
          "source": "roster",
          "kind": "work",
          "activity": "watch",
          "start": "2026-11-26T06:00:00Z",
          "end": "2026-11-26T18:00:00Z"
        },
        {
          "id": "plan/319da134-4c50-5a81-8050-46c5015ef450/2026-11-27",
          "sourceId": "319da134-4c50-5a81-8050-46c5015ef450",
          "source": "roster",
          "kind": "work",
          "activity": "watch",
          "start": "2026-11-27T06:00:00Z",
          "end": "2026-11-27T18:00:00Z"
        },
        {
          "id": "plan/319da134-4c50-5a81-8050-46c5015ef450/2026-11-28",
          "sourceId": "319da134-4c50-5a81-8050-46c5015ef450",
          "source": "roster",
          "kind": "work",
          "activity": "watch",
          "start": "2026-11-28T06:00:00Z",
          "end": "2026-11-28T18:00:00Z"
        },
        {
          "id": "plan/319da134-4c50-5a81-8050-46c5015ef450/2026-11-29",
          "sourceId": "319da134-4c50-5a81-8050-46c5015ef450",
          "source": "roster",
          "kind": "work",
          "activity": "watch",
          "start": "2026-11-29T06:00:00Z",
          "end": "2026-11-29T18:00:00Z"
        }
      ],
      "actual": [
        {
          "id": "log/meridian/vera-brook/2026-11-25/rest-am",
          "sourceId": "log/meridian/vera-brook/2026-11-25/rest-am",
          "source": "fixture",
          "kind": "rest",
          "activity": "rest",
          "start": "2026-11-25T00:00:00Z",
          "end": "2026-11-25T07:00:00Z"
        },
        {
          "id": "log/meridian/vera-brook/2026-11-25/work",
          "sourceId": "log/meridian/vera-brook/2026-11-25/work",
          "source": "fixture",
          "kind": "work",
          "activity": "routine",
          "start": "2026-11-25T07:00:00Z",
          "end": "2026-11-25T18:00:00Z"
        },
        {
          "id": "log/meridian/vera-brook/2026-11-25/rest-pm",
          "sourceId": "log/meridian/vera-brook/2026-11-25/rest-pm",
          "source": "fixture",
          "kind": "rest",
          "activity": "rest",
          "start": "2026-11-25T18:00:00Z",
          "end": "2026-11-26T00:00:00Z"
        },
        {
          "id": "log/meridian/vera-brook/2026-11-26/rest-am",
          "sourceId": "log/meridian/vera-brook/2026-11-26/rest-am",
          "source": "fixture",
          "kind": "rest",
          "activity": "rest",
          "start": "2026-11-26T00:00:00Z",
          "end": "2026-11-26T07:00:00Z"
        },
        {
          "id": "log/meridian/vera-brook/2026-11-26/work",
          "sourceId": "log/meridian/vera-brook/2026-11-26/work",
          "source": "fixture",
          "kind": "work",
          "activity": "routine",
          "start": "2026-11-26T07:00:00Z",
          "end": "2026-11-26T18:00:00Z"
        },
        {
          "id": "log/meridian/vera-brook/2026-11-26/rest-pm",
          "sourceId": "log/meridian/vera-brook/2026-11-26/rest-pm",
          "source": "fixture",
          "kind": "rest",
          "activity": "rest",
          "start": "2026-11-26T18:00:00Z",
          "end": "2026-11-27T00:00:00Z"
        },
        {
          "id": "log/meridian/vera-brook/2026-11-27/rest-am",
          "sourceId": "log/meridian/vera-brook/2026-11-27/rest-am",
          "source": "fixture",
          "kind": "rest",
          "activity": "rest",
          "start": "2026-11-27T00:00:00Z",
          "end": "2026-11-27T07:00:00Z"
        },
        {
          "id": "log/meridian/vera-brook/2026-11-27/work",
          "sourceId": "log/meridian/vera-brook/2026-11-27/work",
          "source": "fixture",
          "kind": "work",
          "activity": "routine",
          "start": "2026-11-27T07:00:00Z",
          "end": "2026-11-27T18:00:00Z"
        },
        {
          "id": "log/meridian/vera-brook/2026-11-27/rest-pm",
          "sourceId": "log/meridian/vera-brook/2026-11-27/rest-pm",
          "source": "fixture",
          "kind": "rest",
          "activity": "rest",
          "start": "2026-11-27T18:00:00Z",
          "end": "2026-11-28T00:00:00Z"
        },
        {
          "id": "log/meridian/vera-brook/2026-11-28/rest-am",
          "sourceId": "log/meridian/vera-brook/2026-11-28/rest-am",
          "source": "fixture",
          "kind": "rest",
          "activity": "rest",
          "start": "2026-11-28T00:00:00Z",
          "end": "2026-11-28T07:00:00Z"
        },
        {
          "id": "log/meridian/vera-brook/2026-11-28/work-am",
          "sourceId": "log/meridian/vera-brook/2026-11-28/work-am",
          "source": "fixture",
          "kind": "work",
          "activity": "routine",
          "start": "2026-11-28T07:00:00Z",
          "end": "2026-11-28T13:00:00Z"
        },
        {
          "id": "log/meridian/vera-brook/2026-11-28/work-pm",
          "sourceId": "log/meridian/vera-brook/2026-11-28/work-pm",
          "source": "fixture",
          "kind": "work",
          "activity": "routine",
          "start": "2026-11-28T15:00:00Z",
          "end": "2026-11-28T18:00:00Z"
        },
        {
          "id": "log/meridian/vera-brook/2026-11-28/rest-pm",
          "sourceId": "log/meridian/vera-brook/2026-11-28/rest-pm",
          "source": "fixture",
          "kind": "rest",
          "activity": "rest",
          "start": "2026-11-28T18:00:00Z",
          "end": "2026-11-29T00:00:00Z"
        },
        {
          "id": "log/meridian/vera-brook/2026-11-29/rest-am",
          "sourceId": "log/meridian/vera-brook/2026-11-29/rest-am",
          "source": "fixture",
          "kind": "rest",
          "activity": "rest",
          "start": "2026-11-29T00:00:00Z",
          "end": "2026-11-29T07:00:00Z"
        },
        {
          "id": "log/meridian/vera-brook/2026-11-29/work",
          "sourceId": "log/meridian/vera-brook/2026-11-29/work",
          "source": "fixture",
          "kind": "work",
          "activity": "routine",
          "start": "2026-11-29T07:00:00Z",
          "end": "2026-11-29T18:00:00Z"
        },
        {
          "id": "log/meridian/vera-brook/2026-11-29/rest-pm",
          "sourceId": "log/meridian/vera-brook/2026-11-29/rest-pm",
          "source": "fixture",
          "kind": "rest",
          "activity": "rest",
          "start": "2026-11-29T18:00:00Z",
          "end": "2026-11-30T00:00:00Z"
        }
      ]
    }
  ],
  "source": {
    "kind": "pinned-fictional-pilot-fixture"
  }
};
  globalThis.WorkRestData = Object.freeze({
    workspace(vessel, weekStart) {
      if (vessel !== fixture.vessel.id || weekStart !== fixture.weekStart) throw new RangeError('Unknown fictional vessel or week');
      return structuredClone(fixture);
    }
  });
})();
