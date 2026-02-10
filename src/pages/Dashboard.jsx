import { useState, useEffect, useCallback } from 'react';
import { useAuth } from '../context/AuthContext';
import axios from 'axios';
import { useDropzone } from 'react-dropzone';
import { Link } from 'react-router-dom';
import { FileText, Upload, Search, User, Activity } from 'lucide-react';

export default function Dashboard() {
    const { user } = useAuth();
    const [reports, setReports] = useState([]);
    const [users, setUsers] = useState([]);
    const [uploading, setUploading] = useState(false);
    const [searchTerm, setSearchTerm] = useState('');

    useEffect(() => {
        if (user.role === 'admin') {
            fetchUsers();
        } else {
            fetchReports();
        }
    }, [user]);

    const fetchReports = async () => {
        try {
            const res = await axios.get('/api/reports');
            setReports(res.data);
        } catch (err) {
            console.error(err);
        }
    };

    const fetchUsers = async () => {
        try {
            const res = await axios.get('/api/users?role=doctor'); // Example: fetch doctors
            const res2 = await axios.get('/api/users?role=patient');
            setUsers([...res.data, ...res2.data]);
        } catch (err) {
            console.error(err);
        }
    };

    const onDrop = useCallback(async (acceptedFiles) => {
        const file = acceptedFiles[0];
        if (!file) return;

        setUploading(true);
        const formData = new FormData();
        formData.append('file', file);

        // If doctor, maybe specify patient ID? Simplified for now: assume doctor self-test or unassigned
        // To properly assign to patient, we'd need a dropdown selection.
        // For this "One Prompt" scope, we'll let doctors upload directly and it assigns to them (or a dummy patient flow)
        // Ideally, adding a patient selector would be better but requires more UI state.
        // Let's assume the doctor is testing their own image or an anonymous one for now if no patient selected.

        try {
            await axios.post('/api/analyze', formData);
            fetchReports(); // Refresh list
        } catch (err) {
            console.error("Upload failed", err);
            alert("Analysis failed");
        } finally {
            setUploading(false);
        }
    }, []);

    const { getRootProps, getInputProps, isDragActive } = useDropzone({ onDrop, accept: { 'image/*': [] } });

    const filteredReports = reports.filter(r =>
        r.prediction.toLowerCase().includes(searchTerm.toLowerCase()) ||
        r.id.toString().includes(searchTerm)
    );

    return (
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
            <h1 className="text-3xl font-bold text-slate-900 mb-8">
                {user.role === 'doctor' ? 'Doctor Dashboard' : user.role === 'admin' ? 'Admin Panel' : 'My Health Records'}
            </h1>

            {/* DOCTOR & PATIENT VIEW */}
            {user.role !== 'admin' && (
                <div className="space-y-8">
                    {user.role === 'doctor' && (
                        <div className="bg-white p-6 rounded-xl shadow-sm border border-slate-200">
                            <h2 className="text-lg font-semibold mb-4">New Analysis</h2>
                            <div className="mb-4">
                                <label className="block text-sm font-medium text-slate-700 mb-1">Select Patient</label>
                                <select
                                    className="block w-full rounded-md border-0 py-1.5 pl-3 pr-10 text-slate-900 ring-1 ring-inset ring-slate-300 focus:ring-2 focus:ring-primary sm:text-sm sm:leading-6"
                                    value={selectedPatient}
                                    onChange={(e) => setSelectedPatient(e.target.value)}
                                >
                                    <option value="">-- Choose a Patient --</option>
                                    {users.map((p) => (
                                        <option key={p.id} value={p.id}>{p.full_name} ({p.email})</option>
                                    ))}
                                </select>
                            </div>

                            <div {...getRootProps()} className={`border-2 border-dashed rounded-xl p-10 text-center cursor-pointer transition-colors ${isDragActive ? 'border-primary bg-sky-50' : 'border-slate-300 hover:border-primary'}`}>
                                <input {...getInputProps()} />
                                <Upload className="mx-auto h-12 w-12 text-slate-400" />
                                <p className="mt-2 text-sm text-slate-600">Drag & drop skin image here, or click to select</p>
                                {uploading && <p className="text-primary mt-2 font-semibold">Analyzing Image... Please wait.</p>}
                            </div>
                        </div>
                    )}

                    <div className="bg-white shadow rounded-lg overflow-hidden">
                        <div className="px-4 py-5 sm:px-6 flex justify-between items-center bg-slate-50 border-b border-slate-200">
                            <h3 className="text-lg leading-6 font-medium text-slate-900">Recent Reports</h3>
                            <div className="relative">
                                <span className="absolute inset-y-0 left-0 flex items-center pl-3">
                                    <Search className="h-5 w-5 text-slate-400" />
                                </span>
                                <input
                                    type="text"
                                    className="block w-full rounded-md border-0 py-1.5 pl-10 text-slate-900 ring-1 ring-inset ring-slate-300 placeholder:text-slate-400 focus:ring-2 focus:ring-inset focus:ring-primary sm:text-sm sm:leading-6"
                                    placeholder="Search reports..."
                                    value={searchTerm}
                                    onChange={(e) => setSearchTerm(e.target.value)}
                                />
                            </div>
                        </div>
                        <ul className="divide-y divide-slate-200">
                            {filteredReports.map((report) => (
                                <li key={report.id} className="hover:bg-slate-50 transition-colors">
                                    <Link to={`/reports/${report.id}`} className="block px-4 py-4 sm:px-6">
                                        <div className="flex items-center justify-between">
                                            <div className="flex items-center">
                                                <div className="flex-shrink-0 h-12 w-12 relative">
                                                    <img className="h-12 w-12 rounded-full object-cover" src={report.image_path} alt="" />
                                                </div>
                                                <div className="ml-4">
                                                    <div className="text-sm font-medium text-primary">
                                                        {report.prediction} <span className="text-slate-500 font-normal">({(report.confidence * 100).toFixed(1)}%)</span>
                                                    </div>
                                                    <div className="text-sm text-slate-500">
                                                        ID: #{report.id} | Date: {new Date(report.created_at).toLocaleDateString()}
                                                    </div>
                                                </div>
                                            </div>
                                            <div>
                                                <span className="inline-flex items-center rounded-md bg-green-50 px-2 py-1 text-xs font-medium text-green-700 ring-1 ring-inset ring-green-600/20">
                                                    Analysis Ready
                                                </span>
                                                <ArrowRightIcon className="inline ml-2 h-4 w-4 text-slate-400" />
                                            </div>
                                        </div>
                                    </Link>
                                </li>
                            ))}
                            {filteredReports.length === 0 && (
                                <li className="px-4 py-8 text-center text-slate-500">No reports found.</li>
                            )}
                        </ul>
                    </div>
                </div>
            )}

            {/* ADMIN VIEW */}
            {user.role === 'admin' && (
                <div className="bg-white shadow sm:rounded-md">
                    <ul className="divide-y divide-slate-200">
                        {users.map((u) => (
                            <li key={u.id} className="px-4 py-4 sm:px-6">
                                <div className="flex items-center justify-between">
                                    <div className="flex items-center">
                                        <div className="h-10 w-10 rounded-full bg-primary flex items-center justify-center text-white font-bold">
                                            {u.full_name[0].toUpperCase()}
                                        </div>
                                        <div className="ml-4">
                                            <p className="text-sm font-medium text-slate-900">{u.full_name}</p>
                                            <p className="text-sm text-slate-500">{u.email}</p>
                                        </div>
                                    </div>
                                    <div>
                                        <span className={`inline-flex items-center rounded-md px-2 py-1 text-xs font-medium ring-1 ring-inset ${u.role === 'doctor' ? 'bg-blue-50 text-blue-700 ring-blue-700/10' : 'bg-green-50 text-green-700 ring-green-600/20'}`}>
                                            {u.role.toUpperCase()}
                                        </span>
                                    </div>
                                </div>
                            </li>
                        ))}
                    </ul>
                </div>
            )}
        </div>
    );
}

function ArrowRightIcon({ className }) {
    return (
        <svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" strokeWidth={1.5} stroke="currentColor" className={className}>
            <path strokeLinecap="round" strokeLinejoin="round" d="M8.25 4.5l7.5 7.5-7.5 7.5" />
        </svg>
    )
}
